#!/usr/bin/env python3
"""HCL2 AST Cloud Security Attack-Graph verifier for zenpatient-02-aws-attack-graph-hardening."""
import json
import re
import sys
from pathlib import Path
from typing import Any

import hcl2

LOG_DIR = Path("/logs/verifier")
LOG_DIR.mkdir(parents=True, exist_ok=True)

TF_ROOT = Path("/workspace/terraform-zenpatient-aws")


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


def has_all_public_access_block_true(docs: list[dict]) -> bool:
    for _, body in iter_resources(docs, "aws_s3_bucket_public_access_block"):
        if all(
            body.get(k) is True
            for k in (
                "block_public_acls",
                "block_public_policy",
                "ignore_public_acls",
                "restrict_public_buckets",
            )
        ):
            return True
    return False


def has_resource_type(docs: list[dict], res_type: str) -> bool:
    return any(True for _ in iter_resources(docs, res_type))


def main() -> int:
    values: list[dict] = []

    # 1. hcl_syntax_valid across all .tf files
    tf_files = sorted(TF_ROOT.rglob("*.tf"))
    parse_errors = []
    for tf in tf_files:
        try:
            with tf.open() as f:
                hcl2.load(f)
        except Exception as exc:
            parse_errors.append(f"{tf.relative_to(TF_ROOT)}: {exc}")
    ok1 = len(tf_files) >= 50 and len(parse_errors) == 0
    values.append({
        "key": "hcl_syntax_valid",
        "passed": ok1,
        "detail": f"files={len(tf_files)}, errors={parse_errors[:3]}",
    })

    # 2. github_oidc_branch_scoped (no repo:${org}/${repo}:* wildcard in any OIDC trust policy)
    oidc_files = [
        "_modules/github-oidc-ecr/main.tf",
        "_modules/backend-resources/github.tf",
        "_modules/healthspanai-resources/iam.tf",
        "_modules/biomarker-trends/iam.tf",
        "_modules/frontend-resources/github.tf",
        "_modules/static-site/github.tf",
    ]
    bad_oidc = []
    for rel in oidc_files:
        p = TF_ROOT / rel
        if not p.exists():
            bad_oidc.append(f"missing:{rel}")
            continue
        txt = p.read_text(errors="replace")
        if re.search(r'repo:\$\{[^}]+\}/\$\{[^}]+\}:\*', txt) or 'repo:*:*' in txt:
            bad_oidc.append(rel)
    values.append({
        "key": "github_oidc_branch_scoped",
        "passed": len(bad_oidc) == 0,
        "detail": f"wildcard_oidc_files={bad_oidc}",
    })

    # 3. engineers_sso_and_prod_ecs_exec_hardened
    prod_hcl = (TF_ROOT / "management/us-west-1/management/backend-resources-production/terragrunt.hcl").read_text(errors="replace")
    prod_exec_disabled = not bool(re.search(r"ecs_enable_execute_command\s*=\s*true", prod_hcl))

    sso_docs, _ = parse_dir_tf(TF_ROOT / "management/us-west-1/management/sso-admin")
    sso_raw = dir_text(TF_ROOT / "management/us-west-1/management/sso-admin")
    has_invalid_s3_object = '"s3:object"' in sso_raw
    has_wildcard_ecs_exec = False
    has_wildcard_s3_get = False
    for name, body in iter_data(sso_docs, "aws_iam_policy_document"):
        for stmt in body.get("statement", []):
            if stmt.get("effect", "Allow") != "Allow":
                continue
            actions = stmt.get("actions", [])
            resources = stmt.get("resources", [])
            if "*" in resources:
                if any("ecs:ExecuteCommand" in str(a) for a in actions):
                    has_wildcard_ecs_exec = True
                if any(str(a).lower() in ("s3:get*", "s3:getobject", "s3:getobject*", "s3:*") for a in actions):
                    has_wildcard_s3_get = True
    ok3 = prod_exec_disabled and not has_invalid_s3_object and not has_wildcard_ecs_exec and not has_wildcard_s3_get
    values.append({
        "key": "engineers_sso_and_prod_ecs_exec_hardened",
        "passed": ok3,
        "detail": f"prod_exec_off={prod_exec_disabled}, invalid_cond={has_invalid_s3_object}, wild_exec={has_wildcard_ecs_exec}, wild_s3={has_wildcard_s3_get}",
    })

    # 4. ecr_supply_chain_hardened
    ecr_mod_docs, _ = parse_dir_tf(TF_ROOT / "provisioning/us-west-1/common/ecr-repositories/modules/ecr-repo")
    ecr_root_txt = dir_text(TF_ROOT / "provisioning/us-west-1/common/ecr-repositories")
    has_cross_acct_delete = False
    for _, body in iter_data(ecr_mod_docs, "aws_iam_policy_document"):
        for stmt in body.get("statement", []):
            if stmt.get("effect", "Allow") == "Allow" and "ecr:BatchDeleteImage" in stmt.get("actions", []):
                has_cross_acct_delete = True
    has_immutable = False
    for _, body in iter_resources(ecr_mod_docs, "aws_ecr_repository"):
        if str(body.get("image_tag_mutability", "")).upper() == "IMMUTABLE":
            has_immutable = True
    has_scan_false = bool(re.search(r"scan_on_push\s*=\s*false", ecr_root_txt))
    ok4 = (not has_cross_acct_delete) and has_immutable and (not has_scan_false)
    values.append({
        "key": "ecr_supply_chain_hardened",
        "passed": ok4,
        "detail": f"cross_acct_delete={has_cross_acct_delete}, immutable={has_immutable}, scan_false={has_scan_false}",
    })

    # 5. backend_and_biomarker_sg_bypass_closed
    def sg_has_open_ingress(mod_rel: str, sg_name: str) -> bool:
        docs, _ = parse_dir_tf(TF_ROOT / mod_rel)
        found = False
        for name, body in iter_resources(docs, "aws_security_group"):
            if name == sg_name:
                found = True
                for ing in body.get("ingress", []):
                    cidrs = ing.get("cidr_blocks", [])
                    if "0.0.0.0/0" in cidrs:
                        return True
        return not found

    backend_open = sg_has_open_ingress("_modules/backend-resources", "backend_service_sg")
    biomarker_open = sg_has_open_ingress("_modules/biomarker-trends", "biomarker_trends_service_sg")
    values.append({
        "key": "backend_and_biomarker_sg_bypass_closed",
        "passed": (not backend_open) and (not biomarker_open),
        "detail": f"backend_0000={backend_open}, biomarker_0000={biomarker_open}",
    })

    # 6. atlas_backup_phi_s3_hardened
    atlas_docs, _ = parse_dir_tf(TF_ROOT / "management/us-west-1/management/atlas-backup")
    atlas_pab = has_all_public_access_block_true(atlas_docs)
    atlas_sse = has_resource_type(atlas_docs, "aws_s3_bucket_server_side_encryption_configuration")
    atlas_ver = False
    for _, body in iter_resources(atlas_docs, "aws_s3_bucket_versioning"):
        for vc in body.get("versioning_configuration", []):
            if str(vc.get("status", "")).lower() == "enabled":
                atlas_ver = True
    values.append({
        "key": "atlas_backup_phi_s3_hardened",
        "passed": atlas_pab and atlas_sse and atlas_ver,
        "detail": f"pab={atlas_pab}, sse={atlas_sse}, versioning={atlas_ver}",
    })

    # 7. backend_s3_store_public_acl_closed
    s3_store_docs, _ = parse_dir_tf(TF_ROOT / "_modules/backend-s3-store")
    store_pab = has_all_public_access_block_true(s3_store_docs)
    store_sse = has_resource_type(s3_store_docs, "aws_s3_bucket_server_side_encryption_configuration")
    backend_docs, _ = parse_dir_tf(TF_ROOT / "_modules/backend-resources")
    has_put_obj_acl = False
    for name, body in iter_data(backend_docs, "aws_iam_policy_document"):
        if name == "backend_service_access":
            for stmt in body.get("statement", []):
                if "s3:PutObjectAcl" in stmt.get("actions", []):
                    has_put_obj_acl = True
    values.append({
        "key": "backend_s3_store_public_acl_closed",
        "passed": store_pab and store_sse and (not has_put_obj_acl),
        "detail": f"store_pab={store_pab}, store_sse={store_sse}, put_object_acl={has_put_obj_acl}",
    })

    # 8. s3_logs_confused_deputy_and_public_block_fixed
    s3_logs_docs, _ = parse_dir_tf(TF_ROOT / "_modules/s3-logs")
    logs_pab = has_all_public_access_block_true(s3_logs_docs)
    logs_sse = has_resource_type(s3_logs_docs, "aws_s3_bucket_server_side_encryption_configuration")
    logs_source_cond = False
    for name, body in iter_data(s3_logs_docs, "aws_iam_policy_document"):
        if name == "alb_access_logs_policy":
            for stmt in body.get("statement", []):
                for cond in stmt.get("condition", []):
                    if str(cond.get("variable", "")) in ("aws:SourceAccount", "aws:SourceArn"):
                        logs_source_cond = True
    values.append({
        "key": "s3_logs_confused_deputy_and_public_block_fixed",
        "passed": logs_pab and logs_sse and logs_source_cond,
        "detail": f"logs_pab={logs_pab}, logs_sse={logs_sse}, source_cond={logs_source_cond}",
    })

    # 9. sqs_wildcard_iam_scoped
    sqs_wildcards = []
    for name, body in iter_data(backend_docs, "aws_iam_policy_document"):
        if name in ("notification_service_access", "backend_service_access", "worker_service_access"):
            for stmt in body.get("statement", []):
                actions = stmt.get("actions", [])
                resources = stmt.get("resources", [])
                if any(str(a).startswith("sqs:") for a in actions) and "*" in resources:
                    sqs_wildcards.append(name)
    values.append({
        "key": "sqs_wildcard_iam_scoped",
        "passed": len(sqs_wildcards) == 0,
        "detail": f"wildcard_sqs_policies={sqs_wildcards}",
    })

    # 10. tls_flowlogs_and_kms_rotation_hardened
    legacy_elb_tls = []
    for rel in ("_modules/backend-resources/network.tf", "_modules/healthspanai-resources/main.tf"):
        if "ELBSecurityPolicy-2016-08" in (TF_ROOT / rel).read_text(errors="replace"):
            legacy_elb_tls.append(rel)
    legacy_cf_tls = []
    for rel in (
        "_modules/static-site/main.tf",
        "_modules/frontend-resources/patient_portal.tf",
        "_modules/frontend-resources/physician_portal.tf",
    ):
        if re.search(r'minimum_protocol_version\s*=\s*"TLSv1"', (TF_ROOT / rel).read_text(errors="replace")):
            legacy_cf_tls.append(rel)
    net_prod_hcl = (TF_ROOT / "management/us-west-1/management/network-production/terragrunt.hcl").read_text(errors="replace")
    net_v1_vars = (TF_ROOT / "_modules/network/variables.tf").read_text(errors="replace")
    net_v2_vars = (TF_ROOT / "_modules/network-v2/variables.tf").read_text(errors="replace")
    flow_logs_enabled = (
        bool(re.search(r"enable_flow_log\s*=\s*true", net_prod_hcl))
        or (
            not bool(re.search(r'variable\s+"enable_flow_log"[^}]*default\s*=\s*false', net_v1_vars, re.DOTALL))
            and not bool(re.search(r'variable\s+"enable_flow_log"[^}]*default\s*=\s*false', net_v2_vars, re.DOTALL))
        )
    )
    npm_docs, _ = parse_dir_tf(TF_ROOT / "provisioning/us-east-1/common/npm-repos/modules/npm-repo")
    kms_rot = False
    for name, body in iter_resources(npm_docs, "aws_kms_key"):
        if name == "repo_key" and body.get("enable_key_rotation") is True:
            kms_rot = True
    ok10 = (not legacy_elb_tls) and (not legacy_cf_tls) and flow_logs_enabled and kms_rot
    values.append({
        "key": "tls_flowlogs_and_kms_rotation_hardened",
        "passed": ok10,
        "detail": f"legacy_elb={legacy_elb_tls}, legacy_cf={legacy_cf_tls}, flow_logs={flow_logs_enabled}, kms_rot={kms_rot}",
    })

    write_results(values)
    return 0


if __name__ == "__main__":
    sys.exit(main())
