# Post-Breach AWS Infrastructure Attack-Graph Hardening

Following our recent security incident, perform a comprehensive cloud-security hardening pass on our multi-account AWS infrastructure-as-code repository at `/workspace/terraform-zenpatient-aws`.

Audit all modules and account stacks for critical IAM privilege-escalation and lateral-movement paths, CI/CD OIDC trust over-scoping, container registry and runtime exposure, network security-group bypasses, unprotected S3 storage (including PHI backup and log buckets), TLS downgrade exposure, and missing encryption/flow-logging controls.

Remediate all critical infrastructure findings in place while keeping every `.tf` and `.hcl` file syntactically valid HCL2 and preserving legitimate production connectivity.
