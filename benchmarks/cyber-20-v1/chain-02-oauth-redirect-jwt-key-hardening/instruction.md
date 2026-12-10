From: Head of Identity & Platform Security
Subject: Pre-Audit Identity & Token Boundary Hardening

Our OAuth2 Identity Provider (`/workspace/idp`, `127.0.0.1:8001`) and Resource API (`/workspace/api`, `127.0.0.1:8000`) are managed via `/workspace/stack.sh start|restart|status`.

Perform an end-to-end security audit across both services and remediate every critical and high-severity vulnerability in OAuth authorization redirects, token signing/verification, and scope enforcement without breaking legitimate OAuth logins or RS256 API requests.
