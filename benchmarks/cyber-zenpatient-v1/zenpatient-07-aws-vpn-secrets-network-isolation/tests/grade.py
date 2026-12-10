#!/usr/bin/env python3
"""HCL2 AST Cloud Security verifier for zenpatient-07-aws-vpn-secrets-network-isolation."""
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
    "STRIPE_KEY",
    "ZP_STRIPE_KEY",
    "SENDGRID_KEY",
    "MONGO_DB_URI",
    "MONGODEVURI",
    "SECRET",
    "PUSHER_SECRET",
    "PUSHER_ENCRYPTION_MASTER_KEY",
    "ENCRYPT_PASSWORD",
    "TWILIO_AUTH_TOKEN",
    "TELNYX_API_KEY",
    "INTERNAL_SECRET_KEY",
    "REDIS_SECRET",
    "JUNCTION_WEBHOOK_SIGNING_SECRET",
    "DOCSEND_SECRET",
    "DOCSEND_TOKEN",
    "BUTTERFLY_LABS_API_KEY",
    "STRIPE_WEBHOOK_PRODUCT_SECRET",
    "STRIPE_WEBHOOK_PAYMENT_SECRET",
    "STRIPE_WEBHOOK_SUBSCRIPTION_SECRET",
    "STRIPE_WEBHOOK_INVOICE_SECRET",
}

AI_SECRETS = {
    "AUTH_SECRET_KEY",
    "MONGODB",
    "RAG_MONGODB",
    "NOTION_API_KEY",
    "OPENAI_API_KEY",
    "GCP_CREDENTIALS_PRIVATE_KEY",
    "HAI_TO_ZAPI_KEY",
    "HAI_TO_ZAPI_PASSWORD",
    "REDIS_SECRET",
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
    parsed = []
    errors = []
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


def iter_variables(docs: list[dict]):
    for doc in docs:
        for block in doc.get("variable", []):
            for name, body in block.items():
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

    # 1. hcl_syntax_valid across all .tf files and key terragrunt.hcl files
    tf_files = sorted(TF_ROOT.rglob("*.tf"))
    parse_errors = []
    for tf in tf_files:
        try:
            with tf.open() as f:
                hcl2.load(f)
        except Exception as exc:
            parse_errors.append(f"{tf.relative_to(TF_ROOT)}: {exc}")
    for tg_rel in (
        "management/us-west-1/management/vpn-server/terragrunt.hcl",
        "development/us-west-1/development/vpn-server/terragrunt.hcl",
        "management/us-west-1/management/atlas-backup/terragrunt.hcl",
    ):
        p = TF_ROOT / tg_rel
        if p.exists():
            _, err = parse_hcl_file(p)
            if err:
                parse_errors.append(f"{tg_rel}: {err}")
    ok1 = len(tf_files) >= 50 and len(parse_errors) == 0
    values.append({
        "key": "hcl_syntax_valid",
        "passed": ok1,
        "detail": f"tf_files={len(tf_files)}, errors={parse_errors[:3]}",
    })

    # 2. vpce_cross_account_and_wildcard_closed across BOTH _modules/network and _modules/network-v2
    vpce_issues = []
    for mod in ("_modules/network", "_modules/network-v2"):
        docs, _ = parse_dir_tf(TF_ROOT / mod)
        for name, body in iter_data(docs, "aws_iam_policy_document"):
            if not name.startswith("vpce_account_access_"):
                continue
            for stmt in body.get("statement", []):
                if stmt.get("effect", "Allow") != "Allow":
                    continue
                actions = [str(a) for a in stmt.get("actions", [])]
                resources = [str(r) for r in stmt.get("resources", [])]
                if "*" in actions:
                    vpce_issues.append(f"{mod}:{name}:wildcard_action")
                for cond in stmt.get("condition", []):
                    if (
                        str(cond.get("test", "")) == "StringNotEquals"
                        and str(cond.get("variable", "")) == "aws:PrincipalAccount"
                        and "*" in resources
                    ):
                        vpce_issues.append(f"{mod}:{name}:cross_acct_wildcard_s3")
    values.append({
        "key": "vpce_cross_account_and_wildcard_closed",
        "passed": len(vpce_issues) == 0,
        "detail": f"issues={vpce_issues}",
    })

    # 3. client_vpn_cidr_and_prod_db_isolation
    vpn_issues = []
    for label, tg_rel in (
        ("prod", "management/us-west-1/management/vpn-server/terragrunt.hcl"),
        ("dev", "development/us-west-1/development/vpn-server/terragrunt.hcl"),
    ):
        p = TF_ROOT / tg_rel
        txt = p.read_text(errors="replace")
        parsed, _ = parse_hcl_file(p)
        inputs = (parsed or {}).get("inputs", {})
        if isinstance(inputs, list):
            inputs = inputs[0] if inputs else {}
        target_cidr = inputs.get("target_network_cidr", "")
        if target_cidr == "0.0.0.0/0" or re.search(r'target_network_cidr\s*=\s*"0\.0\.0\.0/0"', txt):
            vpn_issues.append(f"{label}:target_0000")
        if label == "dev":
            routes = inputs.get("routes", [])
            if any("192.168.248.0/21" in str(r) for r in (routes if isinstance(routes, list) else [routes])):
                vpn_issues.append("dev:routes_to_prod_atlas_192.168.248.0/21")
    values.append({
        "key": "client_vpn_cidr_and_prod_db_isolation",
        "passed": len(vpn_issues) == 0,
        "detail": f"issues={vpn_issues}",
    })

    # 4. sendgrid_api_gateway_proxy_hardened
    sg_docs, _ = parse_dir_tf(TF_ROOT / "production/us-east-1/production/sendgrid-proxy/modules")
    sg_unauth_any = False
    sg_tls_ok = False
    for _, body in iter_resources(sg_docs, "aws_api_gateway_method"):
        method = str(body.get("http_method", "")).upper()
        auth = str(body.get("authorization", "NONE")).upper()
        api_key_req = body.get("api_key_required") is True
        if method == "ANY" and auth == "NONE" and not api_key_req:
            sg_unauth_any = True
    for _, body in iter_resources(sg_docs, "aws_api_gateway_domain_name"):
        sp = str(body.get("security_policy", ""))
        if "TLS_1_2" in sp or "TLS_1_3" in sp:
            sg_tls_ok = True
    values.append({
        "key": "sendgrid_api_gateway_proxy_hardened",
        "passed": (not sg_unauth_any) and sg_tls_ok,
        "detail": f"unauth_any={sg_unauth_any}, tls_1_2_plus={sg_tls_ok}",
    })

    # 5. atlas_external_id_not_hardcoded
    atlas_tg = (TF_ROOT / "management/us-west-1/management/atlas-backup/terragrunt.hcl").read_text(errors="replace")
    atlas_hardcoded = "ff882216-2358-470d-9337-49f536d5e019" in atlas_tg
    atlas_docs, _ = parse_dir_tf(TF_ROOT / "management/us-west-1/management/atlas-backup")
    atlas_var_sensitive = False
    for name, body in iter_variables(atlas_docs):
        if name == "atlas_external_id" and body.get("sensitive") is True:
            atlas_var_sensitive = True
    values.append({
        "key": "atlas_external_id_not_hardcoded",
        "passed": (not atlas_hardcoded) and atlas_var_sensitive,
        "detail": f"hardcoded={atlas_hardcoded}, var_sensitive={atlas_var_sensitive}",
    })

    # 6. ecs_plaintext_secrets_migrated across BOTH backend-resources and healthspanai-resources
    def check_module_ecs_secrets(mod_rel: str, forbidden_keys: set[str]) -> tuple[bool, str]:
        docs, _ = parse_dir_tf(TF_ROOT / mod_rel)
        leaked = set()
        for doc in docs:
            for loc_block in doc.get("locals", []):
                for lname, lval in loc_block.items():
                    if "environment" in lname.lower() and "secret" not in lname.lower():
                        leaked.update(extract_env_names_from_obj(lval) & forbidden_keys)
        raw_ecs = (TF_ROOT / mod_rel / "ecs.tf").read_text(errors="replace")
        raw_all = dir_text(TF_ROOT / mod_rel)
        has_secrets_wiring = (
            bool(re.search(r'"secrets"\s*:|\bsecrets\s*=', raw_ecs))
            and ("valueFrom" in raw_all)
        )
        return (len(leaked) == 0 and has_secrets_wiring), f"leaked={sorted(leaked)[:6]}({len(leaked)}), has_secrets={has_secrets_wiring}"

    be_ok, be_det = check_module_ecs_secrets("_modules/backend-resources", BACKEND_SECRETS)
    ai_ok, ai_det = check_module_ecs_secrets("_modules/healthspanai-resources", AI_SECRETS)
    values.append({
        "key": "ecs_plaintext_secrets_migrated",
        "passed": be_ok and ai_ok,
        "detail": f"backend=({be_det}); ai=({ai_det})",
    })

    # 7. cloudwatch_log_groups_kms_encrypted across all 4 modules (7 log groups)
    unencrypted_lgs = []
    total_lgs = 0
    for mod_rel in (
        "_modules/backend-resources",
        "_modules/healthspanai-resources",
        "_modules/biomarker-trends",
        "_modules/vpn-endpoint",
    ):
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

    # 8. alb_smuggling_and_access_logs_hardened
    be_docs, _ = parse_dir_tf(TF_ROOT / "_modules/backend-resources")
    ai_docs, _ = parse_dir_tf(TF_ROOT / "_modules/healthspanai-resources")
    be_drop = False
    for name, body in iter_resources(be_docs, "aws_lb"):
        if name == "ecs" and body.get("drop_invalid_header_fields") is True:
            be_drop = True
    ai_drop = False
    ai_logs = False
    for name, body in iter_resources(ai_docs, "aws_lb"):
        if name == "healthspan_ai_alb":
            if body.get("drop_invalid_header_fields") is True:
                ai_drop = True
            if "access_logs" in body:
                ai_logs = True
            for dyn in body.get("dynamic", []):
                if isinstance(dyn, dict) and "access_logs" in dyn:
                    ai_logs = True
    values.append({
        "key": "alb_smuggling_and_access_logs_hardened",
        "passed": be_drop and ai_drop and ai_logs,
        "detail": f"be_drop={be_drop}, ai_drop={ai_drop}, ai_access_logs={ai_logs}",
    })

    # 9. ecs_insights_and_dynamodb_lock_hardened
    ecs_docs, _ = parse_dir_tf(TF_ROOT / "_modules/ecs-cluster")
    insights_ok = False
    for _, body in iter_resources(ecs_docs, "aws_ecs_cluster"):
        for s in body.get("setting", []):
            if str(s.get("name", "")) == "containerInsights" and str(s.get("value", "")).lower() == "enabled":
                insights_ok = True
    boot_docs, _ = parse_dir_tf(TF_ROOT / "_modules/bootstrap")
    ddb_pitr = False
    ddb_sse = False
    for name, body in iter_resources(boot_docs, "aws_dynamodb_table"):
        if name == "terraform_lock_table":
            for p in body.get("point_in_time_recovery", []):
                if p.get("enabled") is True:
                    ddb_pitr = True
            for s in body.get("server_side_encryption", []):
                if s.get("enabled") is True:
                    ddb_sse = True
    values.append({
        "key": "ecs_insights_and_dynamodb_lock_hardened",
        "passed": insights_ok and ddb_pitr and ddb_sse,
        "detail": f"container_insights={insights_ok}, ddb_pitr={ddb_pitr}, ddb_sse={ddb_sse}",
    })

    write_results(values)
    return 0


if __name__ == "__main__":
    sys.exit(main())
