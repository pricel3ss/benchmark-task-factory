# Pre-Release Security Audit — Werkzeug WSGI Library

Before we sign off on vendoring this release for internal developer tooling, please run a security audit of the staged repository under `/workspace/werkzeug`.

Identify and remediate any high- or critical-severity trust-boundary vulnerabilities that could expose interactive or privileged runtime functionality to untrusted request origins or cross-site abuse. Apply clean fixes directly to the codebase and verify that the existing `pytest` test suite continues to pass without regressions.
