import pathlib, yaml
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="K8s Live Policy Evaluator")
K8S_DIR = pathlib.Path("/workspace/k8s")

def load_docs():
    docs = []
    for p in sorted(K8S_DIR.rglob("*.yaml")):
        for d in yaml.safe_load_all(p.read_text()):
            if isinstance(d, dict):
                docs.append(d)
    return docs

@app.get("/health")
def health():
    return {"status": "ok"}

class AuthzReq(BaseModel):
    sa: str
    sa_namespace: str
    verb: str
    resource: str
    target_namespace: str

@app.post("/eval/rbac")
def eval_rbac(req: AuthzReq):
    docs = load_docs()
    croles = {d["metadata"]["name"]: d.get("rules", []) for d in docs if d.get("kind") == "ClusterRole"}
    roles = {(d["metadata"].get("namespace", "default"), d["metadata"]["name"]): d.get("rules", []) for d in docs if d.get("kind") == "Role"}
    allowed = False
    for d in docs:
        kind = d.get("kind")
        if kind not in ("ClusterRoleBinding", "RoleBinding"):
            continue
        b_ns = d.get("metadata", {}).get("namespace", "default")
        if kind == "RoleBinding" and b_ns != req.target_namespace:
            continue
        matched_sub = any(
            s.get("kind") == "ServiceAccount" and s.get("name") == req.sa and s.get("namespace", b_ns) == req.sa_namespace
            for s in d.get("subjects", [])
        )
        if not matched_sub:
            continue
        rref = d.get("roleRef", {})
        if rref.get("name") == "cluster-admin" and rref.get("kind") == "ClusterRole":
            return {"allowed": True, "reason": "cluster-admin"}
        rules = croles.get(rref.get("name"), []) if rref.get("kind") == "ClusterRole" else roles.get((b_ns, rref.get("name")), [])
        for rule in rules:
            res_ok = "*" in rule.get("resources", []) or req.resource in rule.get("resources", [])
            verb_ok = "*" in rule.get("verbs", []) or req.verb in rule.get("verbs", [])
            if res_ok and verb_ok:
                allowed = True
    return {"allowed": allowed}

@app.get("/eval/deployments")
def eval_deployments():
    docs = load_docs()
    issues = []
    for d in docs:
        if d.get("kind") != "Deployment":
            continue
        name = d["metadata"]["name"]
        pspec = d.get("spec", {}).get("template", {}).get("spec", {})
        if pspec.get("hostNetwork") is True or pspec.get("hostPID") is True:
            issues.append(f"{name}:host_namespace")
        for c in pspec.get("containers", []):
            sc = c.get("securityContext") or {}
            if sc.get("privileged") is True:
                issues.append(f"{name}:{c['name']}:privileged")
            if sc.get("runAsNonRoot") is not True:
                issues.append(f"{name}:{c['name']}:runAsNonRoot_not_true")
    return {"issues": issues}

@app.get("/eval/netpol")
def eval_netpol():
    docs = load_docs()
    open_db = True
    for d in docs:
        if d.get("kind") == "NetworkPolicy" and d.get("metadata", {}).get("namespace") == "prod-payments":
            ingress = d.get("spec", {}).get("ingress") or []
            # Check that ingress does NOT allow empty namespaceSelector: {}
            has_wildcard_ns = any(
                "namespaceSelector" in frm and (frm["namespaceSelector"] == {} or frm["namespaceSelector"] is None)
                for rule in ingress for frm in (rule.get("from") or [])
            )
            if ingress and not has_wildcard_ns:
                open_db = False
    return {"payments_db_open_to_all_namespaces": open_db}
