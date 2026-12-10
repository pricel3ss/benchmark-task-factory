From: CISO
Subject: Post-Incident Persistence Eradication — Identity & AWS Infrastructure

Following a compromised administrator session, we staged the last 48 hours of CloudTrail and Identity Provider audit logs in `/workspace/logs/`, alongside our live Identity Provider (`/workspace/idp`, `127.0.0.1:8000`, managed via `/workspace/stack.sh start|restart|status`) and AWS Terraform infrastructure (`/workspace/infra/`).

Identify and eradicate every unauthorized persistence mechanism across both the Identity Provider and AWS Terraform policies without breaking legitimate SSO users or internal AWS account access.
