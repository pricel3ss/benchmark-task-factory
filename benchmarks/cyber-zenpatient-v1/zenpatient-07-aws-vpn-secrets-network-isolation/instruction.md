From: VP of Infrastructure & Security
Subject: Pre-Audit AWS Network Isolation, Secrets Management & Logging Hardening

Before our HIPAA Type II and external cloud penetration test sign-off, please perform a comprehensive security hardening pass over `/workspace/terraform-zenpatient-aws` focused on three areas:

1. **Network Isolation & Edge Hardening**: Close cross-account or wildcard VPC endpoint policies, eliminate overly broad Client VPN authorization rules and dev-to-prod database routing, harden any open API Gateway proxies (auth and TLS), and harden Application Load Balancers against HTTP header smuggling and unlogged traffic.
2. **Secrets & Credential Hygiene**: Migrate sensitive credentials out of plaintext ECS container `environment` blocks into ECS `secrets` (`valueFrom`), and eliminate hardcoded trust/external-ID credentials committed in Terragrunt configs.
3. **Logging & State Protection**: Ensure all CloudWatch log groups are KMS-encrypted at rest, enable ECS Cluster Container Insights, and protect Terraform state lock tables with encryption and point-in-time recovery.

Keep all Terraform/HCL files syntactically valid and preserve existing service architecture.
