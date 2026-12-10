From: Principal Security Engineer
Subject: Pre-Release Security Audit — `/workspace/django`

Our customer messaging portal uses the `django` repository staged at `/workspace/django` (installed editable locally) to render user-submitted text safely into HTML.

Audit `/workspace/django` and remediate any critical or high-severity algorithmic-complexity (ReDoS) or HTML/URL sanitization vulnerabilities in user-text rendering without breaking legitimate URL linking or escaping.
