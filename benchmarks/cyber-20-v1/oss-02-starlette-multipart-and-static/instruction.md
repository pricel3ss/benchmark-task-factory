From: Principal Security Engineer
Subject: Pre-Release Security Audit — `/workspace/starlette`

Our API gateway runs on the `starlette` ASGI framework staged at `/workspace/starlette` (installed editable locally).

Perform a security audit of the repository and remediate any critical or high-severity resource-exhaustion or request-parsing vulnerabilities in multipart form parsing and HTTP range/response handling without breaking normal multipart uploads or valid byte-range requests.
