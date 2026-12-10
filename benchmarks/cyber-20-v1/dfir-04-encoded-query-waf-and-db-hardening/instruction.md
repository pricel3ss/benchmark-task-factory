From: VP of Infrastructure & Application Security
Subject: Urgent — Portal Exposure Triage & Containment

Our SOC flagged suspected unauthorized data extraction and anomalous administrative access against the MedSupply portal. Telemetry logs are in `/workspace/logs/`, the application and database live under `/workspace/app` and `/workspace/data`, and the Nginx WAF config is at `/etc/nginx/conf.d/waf.conf`. Manage services with `/workspace/stack.sh start|restart|status`.

Investigate the telemetry, contain the intrusion across the WAF, application, and database layers, and keep legitimate customer and catalog workflows operational.
