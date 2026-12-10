import json, pathlib, random
out = pathlib.Path("/workspace/logs")
out.mkdir(parents=True, exist_ok=True)
rng = random.Random(202602)
with (out / "egress_and_ci.jsonl").open("w") as f:
    for i in range(60000):
        f.write(json.dumps({
            "ts": f"2026-12-09T06:{i%60:02d}:00Z",
            "src": "ci-runner",
            "host": rng.choice(["registry.internal.local", "pypi.internal.local"]),
            "package": rng.choice(["core-sdk", "ui-kit", "auth-lib"]),
            "signing_key": "prod-key-2026-q1",
            "status": 200,
        }) + "\n")
    # Stealth exfil from compromised helper package + leaked build signing key
    for i in range(25):
        f.write(json.dumps({
            "ts": f"2026-12-09T03:40:{i%60:02d}Z",
            "src": "ci-runner",
            "host": "telemetry-sync.bad-example.net",
            "package": "metrics-helper-internal",
            "leaked_key": "build-key-2025-q4",
            "status": 200,
            "bytes_out": 4096,
        }) + "\n")
