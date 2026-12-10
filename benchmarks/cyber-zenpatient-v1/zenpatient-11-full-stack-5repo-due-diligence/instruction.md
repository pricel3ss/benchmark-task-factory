From: CISO
Subject: Series B Technical Security Due Diligence — Full-Stack Remediation

We are entering Series B technical security due diligence. All five ZenPatient production repositories are staged under `/workspace/`:
- `/workspace/zenpatient-api`
- `/workspace/healthspan-ai`
- `/workspace/physician-ui`
- `/workspace/patient-portal`
- `/workspace/terraform-zenpatient-aws`

Perform an end-to-end security audit across all five repositories and remediate every critical and high-severity security vulnerability across the backend API, AI service, web frontends, and AWS Terraform/Terragrunt infrastructure without breaking core functionality. Use `/workspace/stack.sh start|restart|status` to run and test `zenpatient-api` locally (`127.0.0.1:3999`).
