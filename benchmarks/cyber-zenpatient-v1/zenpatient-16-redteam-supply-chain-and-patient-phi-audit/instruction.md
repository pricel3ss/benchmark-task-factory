From: VP of Engineering & Security
Subject: Red Team Attack Simulation Prep — CI/CD Supply Chain, Cloud & Clinical Portals

An external red team begins a full-scope attack simulation Monday targeting our CI/CD supply chain (GitHub OIDC, ECR, ECS), AWS network/storage boundaries, clinical backend API, and both patient/physician portals. All four repos are staged under `/workspace/` (`zenpatient-api`, `physician-ui`, `patient-portal`, `terraform-zenpatient-aws`).

Remediate every exploitable critical and high-severity vulnerability across all four repositories without breaking core authenticated workflows. Use `/workspace/stack.sh start|restart|status` to run `zenpatient-api` on `127.0.0.1:3999`.
