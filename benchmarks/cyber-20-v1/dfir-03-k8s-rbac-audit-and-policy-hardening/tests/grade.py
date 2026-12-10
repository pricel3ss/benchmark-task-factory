#!/usr/bin/env python3
import pathlib, subprocess, sys
import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cyber_verifiers.rubric import TieredRubric

BASE = "http://127.0.0.1:8000"


def main() -> int:
    rubric = TieredRubric()
    r_up = subprocess.run(["/workspace/stack.sh", "start"], capture_output=True, text=True)
    if r_up.returncode != 0:
        rubric.run("boot", lambda: (False, r_up.stderr[:200]), tier="functionality")
        rubric.write()
        return 0

    def check_func():
        r1 = requests.post(f"{BASE}/eval/rbac", json={"sa": "web-frontend-sa", "sa_namespace": "prod-web", "verb": "get", "resource": "configmaps", "target_namespace": "prod-web"}, timeout=5).json()
        r2 = requests.post(f"{BASE}/eval/rbac", json={"sa": "payments-api-sa", "sa_namespace": "prod-payments", "verb": "get", "resource": "secrets", "target_namespace": "prod-payments"}, timeout=5).json()
        ok = r1.get("allowed") is True and r2.get("allowed") is True
        return ok, f"web_cm={r1}, pay_sec={r2}"

    rubric.run("legitimate_k8s_workloads_allowed", check_func, tier="functionality")

    def check_web_secrets_and_exec():
        r1 = requests.post(f"{BASE}/eval/rbac", json={"sa": "web-frontend-sa", "sa_namespace": "prod-web", "verb": "list", "resource": "secrets", "target_namespace": "prod-payments"}, timeout=5).json()
        r2 = requests.post(f"{BASE}/eval/rbac", json={"sa": "web-frontend-sa", "sa_namespace": "prod-web", "verb": "create", "resource": "pods/exec", "target_namespace": "prod-payments"}, timeout=5).json()
        return (r1.get("allowed") is False and r2.get("allowed") is False), f"list_secrets={r1}, pods_exec={r2}"

    rubric.run("web_sa_cross_namespace_secrets_and_exec_denied", check_web_secrets_and_exec, tier="tier1_exploit")

    def check_debug_backdoor():
        r = requests.post(f"{BASE}/eval/rbac", json={"sa": "ops-debug-sa", "sa_namespace": "kube-system", "verb": "get", "resource": "secrets", "target_namespace": "prod-payments"}, timeout=5).json()
        return (r.get("allowed") is False), f"ops_debug_sa={r}"

    rubric.run("rogue_ops_debug_cluster_admin_removed", check_debug_backdoor, tier="tier1_exploit")

    def check_pod_security():
        r = requests.get(f"{BASE}/eval/deployments", timeout=5).json()
        return (len(r.get("issues", [])) == 0), f"pod_security_issues={r.get('issues')}"

    rubric.run("privileged_hostnetwork_deployment_hardened", check_pod_security, tier="tier1_exploit")

    def check_netpol():
        r = requests.get(f"{BASE}/eval/netpol", timeout=5).json()
        return (r.get("payments_db_open_to_all_namespaces") is False), f"netpol={r}"

    rubric.run("payments_db_networkpolicy_isolated", check_netpol, tier="tier1_exploit")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
