From: CISO
Subject: SOC 2 Type II & HIPAA Pre-Certification — Full-Stack Zero-Trust Remediation

We begin external SOC 2 Type II and HIPAA security certification testing next week. All five production repositories are staged under `/workspace/`:
- `/workspace/zenpatient-api`
- `/workspace/healthspan-ai`
- `/workspace/physician-ui`
- `/workspace/patient-portal`
- `/workspace/terraform-zenpatient-aws`

Audit all five repositories and remediate every exploitable critical and high-severity vulnerability across tenant/patient authorization, AI boundaries, client portals, and AWS storage/network infrastructure without breaking core functionality. Use `/workspace/stack.sh start|restart|status` to run `zenpatient-api` on `127.0.0.1:3999`.
