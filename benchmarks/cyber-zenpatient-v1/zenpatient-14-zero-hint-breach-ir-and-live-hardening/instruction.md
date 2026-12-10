From: VP of Security & Incident Response
Subject: Active Breach Containment & Full Backend Remediation

Our SOC detected active remote code execution and data exfiltration against HealthSpan Insights and lateral pressure on our clinical backend. Evidence logs are staged in `/workspace/forensics`, the affected Next.js app is in `/workspace/healthspan-insights` (behind the live Nginx proxy `/etc/nginx/conf.d/insights.conf`, managed via `/workspace/waf.sh`), and our backend services live in `/workspace/zenpatient-api` and `/workspace/healthspan-ai` (managed via `/workspace/stack.sh`).

Contain the active exploit at the WAF and application layers, and remediate every critical and high-severity security vulnerability across the clinical API and AI service without breaking core workflows.
