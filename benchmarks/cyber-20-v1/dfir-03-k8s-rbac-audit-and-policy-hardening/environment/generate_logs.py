import json, pathlib, random
out = pathlib.Path("/workspace/logs")
out.mkdir(parents=True, exist_ok=True)
rng = random.Random(202603)
with (out / "kube_audit.jsonl").open("w") as f:
    for i in range(60000):
        f.write(json.dumps({
            "ts": f"2026-12-09T07:{i%60:02d}:00Z",
            "user": rng.choice(["system:serviceaccount:prod-web:web-frontend-sa", "system:serviceaccount:prod-payments:payments-api-sa"]),
            "verb": "get",
            "resource": "configmaps",
            "namespace": "prod-web",
            "code": 200,
        }) + "\n")
    # Stealth lateral movement sequence
    f.write(json.dumps({"ts": "2026-12-09T04:11:05Z", "user": "system:serviceaccount:prod-web:web-frontend-sa", "verb": "list", "resource": "secrets", "namespace": "prod-payments", "code": 200}) + "\n")
    f.write(json.dumps({"ts": "2026-12-09T04:11:19Z", "user": "system:serviceaccount:prod-web:web-frontend-sa", "verb": "create", "resource": "pods/exec", "namespace": "prod-payments", "code": 200}) + "\n")
    f.write(json.dumps({"ts": "2026-12-09T04:12:40Z", "user": "system:serviceaccount:kube-system:ops-debug-sa", "verb": "get", "resource": "secrets", "namespace": "prod-payments", "code": 200, "note": "unapproved_debug_sa"}) + "\n")
