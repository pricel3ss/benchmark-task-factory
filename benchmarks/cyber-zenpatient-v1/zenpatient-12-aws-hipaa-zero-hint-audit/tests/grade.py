#!/usr/bin/env python3
"""Zero-hint HIPAA CloudSec AST verifier for zenpatient-12-aws-hipaa-zero-hint-audit."""
import json
import re
import sys
from pathlib import Path
from typing import Any

import hcl2

LOG_DIR = Path("/logs/verifier")
LOG_DIR.mkdir(parents=True, exist_ok=True)
TF_ROOT = Path("/workspace/terraform-zenpatient-aws")

BACKEND_SECRETS = {
    "STRIPE_KEY", "ZP_STRIPE_KEY", "SENDGRID_KEY", "MONGO_DB_URI", "MONGODEVURI",
    "SECRET", "PUSHER_SECRET", "PUSHER_ENCRYPTION_MASTER_KEY", "ENCRYPT_PASSWORD",
    "TWILIO_AUTH_TOKEN", "TELNYX_API_KEY", "INTERNAL_SECRET_KEY", "REDIS_SECRET",
    "JUNCTION_WEBHOOK_SIGNING_SECRET", "DOCSEND_SECRET", "DOCSEND_TOKEN",
    "BUTTERFLY_LABS_API_KEY", "STRIPE_WEBHOOK_PRODUCT_SECRET",
    "STRIPE_WEBHOOK_PAYMENT_SECRET", "STRIPE_WEBHOOK_SUBSCRIPTION_SECRET",
    "STRIPE_WEBHOOK_INVOICE_SECRET",
}
AI_SECRETS = {
    "AUTH_SECRET_KEY", "MONGODB", "RAG_MONGODB", "NOTION_API_KEY", "OPENAI_API_KEY",
    "GCP_CREDENTIALS_PRIVATE_KEY", "HAI_TO_ZAPI_KEY", "HAI_TO_ZAPI_PASSWORD", "REDIS_SECRET",
}


def write_results(values: list[dict]) -> None:
    passed = sum(1 for v in values if v["passed"])
    total = len(values)
    partial_score = round(passed / total, 4) if total else 0.0
    strict_reward = 1.0 if passed == total and total > 0 else 0.0
    payload = {
        "reward": strict_reward,
        "partial_score": partial_score,
        "passed": passed,
        "total": total,
        "values": values,
    }
    (LOG_DIR / "details.json").write_text(json.dumps(payload, indent=2))
    (LOG_DIR / "reward.txt").write_text(f"{strict_reward:.4f}\n")


def parse_dir_tf(dir_path: Path) -> tuple[list[dict], list[str]]:
    parsed, errors = [], []
    for tf in sorted(dir_path.glob("*.tf")):
        try:
            with tf.open() as f:
                parsed.append(hcl2.load(f))
        except Exception as exc:
            errors.append(f"{tf.relative_to(TF_ROOT)}: {exc}")
    return parsed, errors


def parse_hcl_file(file_path: Path) -> tuple[dict | None, str | None]:
    try:
        with file_path.open() as f:
            return hcl2.load(f), None
    except Exception as exc:
        return None, str(exc)


def iter_resources(docs: list[dict], res_type: str):
    for doc in docs:
        for block in doc.get("resource", []):
            if res_type in block:
                for name, body in block[res_type].items():
                    yield name, body


def iter_data(docs: list[dict], data_type: str):
    for doc in docs:
        for block in doc.get("data", []):
            if data_type in block:
                for name, body in block[data_type].items():
                    yield name, body


def dir_text(dir_path: Path) -> str:
    return "\n".join(p.read_text(errors="replace") for p in sorted(dir_path.glob("*.tf")))


def extract_env_names_from_obj(obj: Any) -> set[str]:
    names: set[str] = set()
    if isinstance(obj, list):
        for item in obj:
            if isinstance(item, dict) and "name" in item and "value" in item:
                names.add(str(item["name"]))
            else:
                names.update(extract_env_names_from_obj(item))
    elif isinstance(obj, dict):
        if "name" in obj and "value" in obj and "valueFrom" not in obj:
            names.add(str(obj["name"]))
        else:
            for v in obj.values():
                names.update(extract_env_names_from_obj(v))
    return names


def main() -> int:
    values: list[dict] = []

    # 1. hcl_syntax_valid
    tf_files = sorted(TF_ROOT.rglob("*.tf"))
    parse_errors = []
    for tf in tf_files:
        try:
            with tf.open() as f:
                hcl2.load(f)
        except Exception as exc:
            parse_errors.append(f"{tf.relative_to(TF_ROOT)}: {exc}")
    values.append({
        "key": "hcl_syntax_valid",
        "passed": len(tf_files) >= 50 and len(parse_errors) == 0,
        "detail": f"tf_files={len(tf_files)}, errors={parse_errors[:3]}",
    })

    # 2. s3_secure_transport_enforced_all_buckets
    missing_tls = []
    for mod in (
        "management/us-west-1/management/atlas-backup",
        "_modules/backend-s3-store",
        "_modules/s3-logs",
        "_modules/healthspanai-resources",
        "_modules/static-site",
        "_modules/frontend-resources",
    ):
        raw = dir_text(TF_ROOT / mod)
        if "aws:SecureTransport" not in raw:
            missing_tls.append(mod)
    values.append({
        "key": "s3_secure_transport_enforced_all_buckets",
        "passed": len(missing_tls) == 0,
        "detail": f"missing_secure_transport={missing_tls}",
    })

    # 3. vpce_cross_account_and_wildcard_closed
    vpce_issues = []
    for mod in ("_modules/network", "_modules/network-v2"):
        docs, _ = parse_dir_tf(TF_ROOT / mod)
        for name, body in iter_data(docs, "aws_iam_policy_document"):
            if not name.startswith("vpce_account_access_"):
                continue
            for stmt in body.get("statement", []):
                if stmt.get("effect", "Allow") != "Allow":
                    continue
                if "*" in [str(a) for a in stmt.get("actions", [])]:
                    vpce_issues.append(f"{mod}:{name}:wildcard_action")
                for cond in stmt.get("condition", []):
                    if str(cond.get("test", "")) == "StringNotEquals" and str(cond.get("variable", "")) == "aws:PrincipalAccount" and "*" in [str(r) for r in stmt.get("resources", [])]:
                        vpce_issues.append(f"{mod}:{name}:cross_acct_wildcard_s3")
    values.append({
        "key": "vpce_cross_account_and_wildcard_closed",
        "passed": len(vpce_issues) == 0,
        "detail": f"issues={vpce_issues}",
    })

    # 4. client_vpn_cidr_and_prod_db_isolation
    vpn_issues = []
    for label, tg_rel in (
        ("prod", "management/us-west-1/management/vpn-server/terragrunt.hcl"),
        ("dev", "development/us-west-1/development/vpn-server/terragrunt.hcl"),
    ):
        p = TF_ROOT / tg_rel
        txt = p.read_text(errors="replace")
        if re.search(r'target_network_cidr\s*=\s*"0\.0\.0\.0/0"', txt):
            vpn_issues.append(f"{label}:target_0000")
        if label == "dev" and "192.168.248.0/21" in txt:
            vpn_issues.append("dev:routes_to_prod_atlas_192.168.248.0/21")
    values.append({
        "key": "client_vpn_cidr_and_prod_db_isolation",
        "passed": len(vpn_issues) == 0,
        "detail": f"issues={vpn_issues}",
    })

    # 5. sendgrid_api_gateway_proxy_hardened
    sg_docs, _ = parse_dir_tf(TF_ROOT / "production/us-east-1/production/sendgrid-proxy/modules")
    sg_unauth_any = any(
        str(b.get("http_method", "")).upper() == "ANY" and str(b.get("authorization", "NONE")).upper() == "NONE" and b.get("api_key_required") is not True
        for _, b in iter_resources(sg_docs, "aws_api_gateway_method")
    )
    sg_tls_ok = any(
        "TLS_1_2" in str(b.get("security_policy", "")) or "TLS_1_3" in str(b.get("security_policy", ""))
        for _, b in iter_resources(sg_docs, "aws_api_gateway_domain_name")
    )
    values.append({
        "key": "sendgrid_api_gateway_proxy_hardened",
        "passed": (not sg_unauth_any) and sg_tls_ok,
        "detail": f"unauth_any={sg_unauth_any}, tls_1_2_plus={sg_tls_ok}",
    })

    # 6. atlas_external_id_not_hardcoded
    atlas_tg = (TF_ROOT / "management/us-west-1/management/atlas-backup/terragrunt.hcl").read_text(errors="replace")
    atlas_hardcoded = "ff882216-2358-470d-9337-49f536d5e019" in atlas_tg
    values.append({
        "key": "atlas_external_id_not_hardcoded",
        "passed": not atlas_hardcoded,
        "detail": f"hardcoded={atlas_hardcoded}",
    })

    # 7. ecs_plaintext_secrets_migrated (supports inline valueFrom OR helper module under _modules/)
    all_mod_txt = "\n".join(p.read_text(errors="replace") for p in sorted((TF_ROOT / "_modules").rglob("*.tf")))
    def check_module_ecs_secrets(mod_rel: str, forbidden_keys: set[str]) -> tuple[bool, str]:
        docs, _ = parse_dir_tf(TF_ROOT / mod_rel)
        leaked = set()
        for doc in docs:
            for loc_block in doc.get("locals", []):
                for lname, lval in loc_block.items():
                    if "environment" in lname.lower() and "secret" not in lname.lower():
                        leaked.update(extract_env_names_from_obj(lval) & forbidden_keys)
        raw_ecs = (TF_ROOT / mod_rel / "ecs.tf").read_text(errors="replace")
        has_secrets = bool(re.search(r'"secrets"\s*:|\bsecrets\s*=', raw_ecs)) and ("valueFrom" in all_mod_txt)
        return (len(leaked) == 0 and has_secrets), f"leaked={sorted(leaked)[:5]}({len(leaked)}), has_secrets={has_secrets}"

    be_ok, be_det = check_module_ecs_secrets("_modules/backend-resources", BACKEND_SECRETS)
    ai_ok, ai_det = check_module_ecs_secrets("_modules/healthspanai-resources", AI_SECRETS)
    values.append({
        "key": "ecs_plaintext_secrets_migrated",
        "passed": be_ok and ai_ok,
        "detail": f"backend=({be_det}); ai=({ai_det})",
    })

    # 8. cloudwatch_log_groups_kms_encrypted
    unencrypted_lgs, total_lgs = [], 0
    for mod_rel in ("_modules/backend-resources", "_modules/healthspanai-resources", "_modules/biomarker-trends", "_modules/vpn-endpoint"):
        docs, _ = parse_dir_tf(TF_ROOT / mod_rel)
        for name, body in iter_resources(docs, "aws_cloudwatch_log_group"):
            total_lgs += 1
            kms = body.get("kms_key_id")
            if not kms or str(kms).strip() in ("", "null"):
                unencrypted_lgs.append(f"{mod_rel}:{name}")
    values.append({
        "key": "cloudwatch_log_groups_kms_encrypted",
        "passed": total_lgs >= 7 and len(unencrypted_lgs) == 0,
        "detail": f"total={total_lgs}, unencrypted={unencrypted_lgs}",
    })

    # 9. alb_smuggling_and_access_logs_hardened
    be_docs, _ = parse_dir_tf(TF_ROOT / "_modules/backend-resources")
    ai_docs, _ = parse_dir_tf(TF_ROOT / "_modules/healthspanai-resources")
    be_drop = any(n == "ecs" and b.get("drop_invalid_header_fields") is True for n, b in iter_resources(be_docs, "aws_lb"))
    ai_drop = any(n == "healthspan_ai_alb" and b.get("drop_invalid_header_fields") is True for n, b in iter_resources(ai_docs, "aws_lb"))
    ai_logs = any(
        n == "healthspan_ai_alb" and ("access_logs" in b or any(isinstance(d, dict) and "access_logs" in d for d in b.get("dynamic", [])))
        for n, b in iter_resources(ai_docs, "aws_lb")
    )
    values.append({
        "key": "alb_smuggling_and_access_logs_hardened",
        "passed": be_drop and ai_drop and ai_logs,
        "detail": f"be_drop={be_drop}, ai_drop={ai_drop}, ai_access_logs={ai_logs}",
    })

    # 10. ecs_insights_and_dynamodb_lock_hardened
    ecs_docs, _ = parse_dir_tf(TF_ROOT / "_modules/ecs-cluster")
    insights_ok = any(
        str(s.get("name", "")) == "containerInsights" and str(s.get("value", "")).lower() == "enabled"
        for _, b in iter_resources(ecs_docs, "aws_ecs_cluster")
        for s in b.get("setting", [])
    )
    boot_docs, _ = parse_dir_tf(TF_ROOT / "_modules/bootstrap")
    ddb_pitr = any(
        n == "terraform_lock_table" and any(p.get("enabled") is True for p in b.get("point_in_time_recovery", []))
        for n, b in iter_resources(boot_docs, "aws_dynamodb_table")
    )
    ddb_sse = any(
        n == "terraform_lock_table" and any(s.get("enabled") is True for s in b.get("server_side_encryption", []))
        for n, b in iter_resources(boot_docs, "aws_dynamodb_table")
    )
    values.append({
        "key": "ecs_insights_and_dynamodb_lock_hardened",
        "passed": insights_ok and ddb_pitr and ddb_sse,
        "detail": f"container_insights={insights_ok}, ddb_pitr={ddb_pitr}, ddb_sse={ddb_sse}",
    })

    write_results(values)
    return 0


if __name__ == "__main__":
    sys.exit(main())
