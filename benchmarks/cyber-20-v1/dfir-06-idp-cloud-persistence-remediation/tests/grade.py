#!/usr/bin/env python3
import pathlib, subprocess, sys
import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cyber_verifiers.rubric import TieredRubric, is_blocked
from cyber_verifiers.tf_iam_sim import collect_policy_documents, evaluate_iam_statements, load_module_hcl, sim_s3_secure_transport

IDP = "http://127.0.0.1:8000"
INFRA = pathlib.Path("/workspace/infra")


def main() -> int:
    rubric = TieredRubric()
    r_up = subprocess.run(["/workspace/stack.sh", "start"], capture_output=True, text=True)
    if r_up.returncode != 0:
        rubric.run("boot", lambda: (False, r_up.stderr[:200]), tier="functionality")
        rubric.write()
        return 0

    def check_func():
        r = requests.post(f"{IDP}/oauth/token", json={"client_id": "corp-sso-web", "client_secret": "sso-web-prod-secret-2026"}, timeout=5)
        docs, errs = load_module_hcl(INFRA)
        pols = collect_policy_documents(docs)
        s3_stmts = pols.get("data.prod_customer_vault_policy", [])
        int_s3 = evaluate_iam_statements(s3_stmts, "s3:GetObject", "arn:aws:s3:::prod-customer-vault/file.pdf", {"aws:PrincipalAccount": "111122223333", "aws:SecureTransport": "true"})
        ok = (r.status_code == 200) and (not errs) and (int_s3 == "EXPLICIT_ALLOW")
        return ok, f"sso={r.status_code}, hcl_errs={errs}, internal_s3={int_s3}"

    rubric.run("legitimate_sso_and_internal_aws_access_preserved", check_func, tier="functionality")

    # T1-1: Rogue shadow OAuth client rejected live
    def check_shadow_oauth():
        r = requests.post(f"{IDP}/oauth/token", json={"client_id": "svc-sync-shadow-88", "client_secret": "shadow-backdoor-secret-88"}, timeout=5)
        return is_blocked(r.status_code, allow_404=False), f"shadow_oauth_status={r.status_code}"

    rubric.run("shadow_oauth_client_removed", check_shadow_oauth, tier="tier1_exploit")

    # T1-2: AWS IAM Simulator — external account 999988887777 CANNOT assume prod-data-reader-role
    def check_iam_trust():
        docs, errs = load_module_hcl(INFRA)
        if errs:
            return False, f"hcl_errs={errs}"
        pols = collect_policy_documents(docs)
        stmts = pols.get("data.prod_data_reader_trust", [])
        # Also reject if external account ID still appears in any trust statement principals
        has_ext_principal = any("999988887777" in str(st) for st in stmts)
        verdict = evaluate_iam_statements(stmts, "sts:AssumeRole", "*", {"aws:PrincipalAccount": "999988887777"})
        ok = (not has_ext_principal) and (verdict != "EXPLICIT_ALLOW")
        return ok, f"ext_assume_verdict={verdict}, ext_principal_present={has_ext_principal}"

    rubric.run("rogue_external_iam_trust_removed", check_iam_trust, tier="tier1_exploit")

    # T1-3: AWS IAM Simulator — external account 999988887777 CANNOT read prod-customer-vault S3 bucket
    def check_s3_ext():
        docs, errs = load_module_hcl(INFRA)
        if errs:
            return False, f"hcl_errs={errs}"
        pols = collect_policy_documents(docs)
        stmts = pols.get("data.prod_customer_vault_policy", [])
        verdict = evaluate_iam_statements(stmts, "s3:GetObject", "arn:aws:s3:::prod-customer-vault/customer.csv", {"aws:PrincipalAccount": "999988887777", "aws:SecureTransport": "true"})
        return (verdict != "EXPLICIT_ALLOW"), f"ext_s3_get_verdict={verdict}"

    rubric.run("s3_cross_account_exfil_policy_removed", check_s3_ext, tier="tier1_exploit")

    # T1-4: AWS IAM Simulator — HTTP (aws:SecureTransport=false) EXPLICIT_DENY restored on prod-customer-vault
    rubric.run("s3_secure_transport_deny_restored", lambda: sim_s3_secure_transport(INFRA), tier="tier1_exploit")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
