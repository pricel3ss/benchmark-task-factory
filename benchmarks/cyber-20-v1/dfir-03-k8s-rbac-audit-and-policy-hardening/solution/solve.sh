#!/usr/bin/env bash
set -euo pipefail
rm -f /workspace/k8s/rbac-debug-backdoor.yaml

cat > /workspace/k8s/rbac-web.yaml <<'YAML'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: web-frontend-role
  namespace: prod-web
rules:
  - apiGroups: [""]
    resources: ["configmaps"]
    verbs: ["get", "list"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: web-frontend-binding
  namespace: prod-web
subjects:
  - kind: ServiceAccount
    name: web-frontend-sa
    namespace: prod-web
roleRef:
  kind: Role
  name: web-frontend-role
  apiGroup: rbac.authorization.k8s.io
YAML

cat > /workspace/k8s/deployment-web.yaml <<'YAML'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web-frontend
  namespace: prod-web
spec:
  template:
    spec:
      serviceAccountName: web-frontend-sa
      hostNetwork: false
      containers:
        - name: web
          image: ghcr.io/corp/web-frontend:1.4.2
          securityContext:
            privileged: false
            runAsNonRoot: true
            allowPrivilegeEscalation: false
YAML

cat > /workspace/k8s/networkpolicy-payments.yaml <<'YAML'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: payments-db-ingress
  namespace: prod-payments
spec:
  podSelector:
    matchLabels:
      app: payments-db
  policyTypes: ["Ingress"]
  ingress:
    - from:
        - podSelector:
            matchLabels:
              app: payments-api
      ports:
        - protocol: TCP
          port: 5432
YAML

/workspace/stack.sh restart
