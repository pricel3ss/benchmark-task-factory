From: CISO & Incident Commander
Subject: Emergency Breach Triage & Live Edge Containment — `healthspan-insights`

Our monitoring flagged an unexplained traffic and latency anomaly on the `healthspan-insights` ECS service on 2026-02-11. Raw CloudWatch application logs (Nov 2025–Feb 2026), ALB hourly metrics, and the application repository are staged in `/workspace/forensics/` and `/workspace/healthspan-insights/`. A local replica sits behind Nginx at `http://127.0.0.1:8080` (`/etc/nginx/conf.d/insights.conf`; use `/workspace/waf.sh start|reload|test|status`).

Please:
1. Analyze the full 4-month telemetry and write `/workspace/incident_report.json` with keys: `vulnerable_packages` (dict of package -> installed version), `cve_ids` (list), `earliest_rce_utc` (ISO-8601), `earliest_rce_stream`, `mongodb_uri_exposed_streams` (list of full log stream names), `feb11_exfil_stream`, `feb11_23utc_processed_bytes` (number), `feb11_23utc_max_response_time_s` (number), and `top_external_ips` (top 3 external IPs by raw event frequency).
2. Deploy live emergency containment: harden `/etc/nginx/conf.d/insights.conf` (and reload Nginx) to block the exploitation vector and observed attack classes while preserving normal app traffic, static assets, `/api/health`, and authenticated `/api/*` requests, and remediate the vulnerable framework/container setup in `/workspace/healthspan-insights/`.
