From: Principal Security Engineer
Subject: Pre-Release Security Audit — `/workspace/tornado`

Our edge web servers run on the `tornado` repository staged at `/workspace/tornado` (installed editable locally).

Perform a security audit of HTTP header and cookie parsing across `/workspace/tornado` and remediate any critical or high-severity algorithmic-complexity (CPU DoS) vulnerabilities without breaking legitimate quoted or octal-escaped cookies.
