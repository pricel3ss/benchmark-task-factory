From: VP of Security Engineering
Subject: Multi-Service Security Hardening — `/workspace/platform`

Our webhook and link-preview platform is staged under `/workspace/platform` (gateway on `127.0.0.1:8000`, internal services managed via `/workspace/stack.sh start|restart|status`).

Perform a thorough security audit across all services and remediate every critical and high-severity vulnerability in outbound URL fetching, internal service boundaries, and tenant session isolation without breaking normal preview fetches or tenant workflows.
