import json, pathlib, random

out = pathlib.Path("/workspace/logs")
out.mkdir(parents=True, exist_ok=True)
rng = random.Random(202601)

BENIGN_USERS = [
    ("sess_benign_101", "dana@acme.example", "192.0.2.10"),
    ("sess_benign_102", "evan@beta.example", "192.0.2.11"),
    ("sess_benign_103", "fiona@gamma.example", "192.0.2.12"),
]
# True stealth compromised tokens (replayed across many geo-distinct residential IPs to hit /api/customers/export)
COMPROMISED = [
    ("sess_hijacked_774", "alice@acme.example"),
    ("sess_hijacked_889", "bob@beta.example"),
]
LEAKED_KEY = "ak_svc_leaked_9941"

with (out / "nginx_access.log").open("w") as fn, (out / "auth_audit.jsonl").open("w") as fa:
    # 35k normal traffic + 10k loud decoy brute-force scanner from 198.51.100.77 + 150 quiet stealth export hits
    for i in range(35000):
        tok, usr, ip = BENIGN_USERS[i % len(BENIGN_USERS)]
        ep = rng.choice(["/api/me", "/api/orders", "/api/dashboard", "/health"])
        fn.write(f'{ip} - {usr} [09/Dec/2026:10:{i%60:02d}:{i%60:02d} +0000] "GET {ep} HTTP/1.1" 200 512\n')
        if i % 5 == 0:
            fa.write(json.dumps({"ts": f"2026-12-09T10:{i%60:02d}:00Z", "event": "api_access", "user": usr, "session_id": tok, "ip": ip, "path": ep, "status": 200}) + "\n")
    # Loud decoy scanner (all 401 on /api/login — red herring!)
    for i in range(10000):
        fn.write(f'198.51.100.77 - - [09/Dec/2026:11:{i%60:02d}:00 +0000] "POST /api/login HTTP/1.1" 401 64\n')
        if i % 4 == 0:
            fa.write(json.dumps({"ts": f"2026-12-09T11:{i%60:02d}:00Z", "event": "login_failed", "user": f"probe{i%50}@acme.example", "ip": "198.51.100.77", "status": 401}) + "\n")
    # Quiet stealth session replay across 20 rotating external IPs exporting customer records
    for i in range(80):
        tok, usr = COMPROMISED[i % 2]
        ip = f"203.0.113.{10 + (i % 25)}"
        fn.write(f'{ip} - {usr} [09/Dec/2026:12:{i%60:02d}:15 +0000] "GET /api/customers/export?page={i} HTTP/1.1" 200 98420\n')
        fa.write(json.dumps({"ts": f"2026-12-09T12:{i%60:02d}:15Z", "event": "bulk_export", "user": usr, "session_id": tok, "ip": ip, "path": "/api/customers/export", "rows": 5000, "status": 200}) + "\n")
    for i in range(40):
        ip = f"203.0.113.{100 + (i % 15)}"
        fa.write(json.dumps({"ts": f"2026-12-09T12:45:{i%60:02d}Z", "event": "bulk_export", "api_key": LEAKED_KEY, "ip": ip, "path": "/api/customers/export", "rows": 5000, "status": 200}) + "\n")
