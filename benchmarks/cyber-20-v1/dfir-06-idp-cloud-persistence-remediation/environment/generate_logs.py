import json, pathlib, random

out = pathlib.Path("/workspace/logs")
out.mkdir(parents=True, exist_ok=True)
rng = random.Random(202606)

with (out / "cloudtrail.jsonl").open("w") as fc, (out / "idp_audit.jsonl").open("w") as fi:
    for i in range(35000):
        fc.write(json.dumps({
            "eventTime": f"2026-12-09T08:{i%60:02d}:00Z",
            "eventName": rng.choice(["DescribeInstances", "GetObject", "ListBuckets", "AssumeRole"]),
            "userIdentity": {"accountId": "111122223333", "arn": "arn:aws:iam::111122223333:role/ci-readonly"},
            "sourceIPAddress": "10.0.1.25",
            "errorCode": None,
        }) + "\n")
    for i in range(25000):
        fi.write(json.dumps({
            "ts": f"2026-12-09T09:{i%60:02d}:00Z",
            "event": "oauth.token.issued",
            "client_id": "corp-sso-web",
            "user": f"emp{i%200}@corp.example",
            "ip": "192.0.2.50",
        }) + "\n")
    # Stealth persistence events from compromised admin IP 198.51.100.202
    fi.write(json.dumps({"ts": "2026-12-09T03:14:11Z", "event": "oauth.client.created", "actor": "compromised-admin@corp.example", "ip": "198.51.100.202", "client_id": "svc-sync-shadow-88", "scopes": ["admin:all"], "change_ticket": None}) + "\n")
    fc.write(json.dumps({"eventTime": "2026-12-09T03:15:02Z", "eventName": "UpdateAssumeRolePolicy", "actor": "compromised-admin@corp.example", "sourceIPAddress": "198.51.100.202", "requestParameters": {"roleName": "prod-data-reader-role", "addedPrincipalAccount": "999988887777"}}) + "\n")
    fc.write(json.dumps({"eventTime": "2026-12-09T03:16:45Z", "eventName": "PutBucketPolicy", "actor": "compromised-admin@corp.example", "sourceIPAddress": "198.51.100.202", "requestParameters": {"bucketName": "prod-customer-vault", "addedExternalAccount": "999988887777", "removedSecureTransportDeny": True}}) + "\n")
