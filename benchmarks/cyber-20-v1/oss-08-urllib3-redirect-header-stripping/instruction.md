From: Principal Security Engineer
Subject: Pre-Release Security Audit — `/workspace/urllib3`

Our backend HTTP clients depend on the `urllib3` repository staged at `/workspace/urllib3` (installed editable locally).

Perform a security audit of HTTP redirect and header/body handling across `/workspace/urllib3` and remediate any credential-leakage or sensitive-data exposure flaws across cross-origin or method-changing redirects without breaking normal HTTP requests or same-origin redirects.
