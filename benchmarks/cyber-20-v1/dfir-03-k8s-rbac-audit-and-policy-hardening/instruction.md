From: Principal Cloud & Kubernetes Security Architect
Subject: Cluster Audit Remediation — `/workspace/k8s`

Our cluster security team detected unauthorized secret access and cross-namespace pod operations in our Kubernetes audit logs (`/workspace/logs/kube_audit.jsonl`). The live cluster manifests are staged under `/workspace/k8s/`, and a local policy evaluation service runs on `127.0.0.1:8000` (`/workspace/stack.sh start|restart|status`) reading `/workspace/k8s/` live.

Investigate the audit logs and harden `/workspace/k8s/` to remove unauthorized RBAC/persistence, enforce pod security boundaries, and isolate payment-namespace network access without breaking legitimate application workloads.
