import json, pathlib, random

out = pathlib.Path("/workspace/logs")
out.mkdir(parents=True, exist_ok=True)
rng = random.Random(202605)

with (out / "webhook_ingest.jsonl").open("w") as fw:
    for i in range(45000):
        merch = f"merch_{i%5+1}"
        fw.write(json.dumps({"ts": f"2026-12-09T09:{i%60:02d}:00Z", "partner": "stripe_primary", "merchant": merch, "event_id": f"evt_ok_{i}", "amount_cents": 2500, "status": 200}) + "\n")
    # Loud decoy malformed 400 webhooks
    for i in range(5000):
        fw.write(json.dumps({"ts": f"2026-12-09T10:{i%60:02d}:00Z", "partner": "unknown", "event_id": f"bad_{i}", "status": 400, "error": "invalid_json"}) + "\n")
    # Stealth replay + leaked legacy partner secret whsec_legacy_partner_991
    for i in range(30):
        fw.write(json.dumps({
            "ts": f"2026-12-09T11:20:{i%60:02d}Z",
            "partner": "legacy_partner",
            "secret_id": "whsec_legacy_partner_991",
            "merchant": "merch_1",
            "event_id": "evt_replayed_4410",
            "header_timestamp_age_sec": 172800,
            "amount_cents": 50000,
            "status": 200,
            "note": "duplicate_credit_detected"
        }) + "\n")
