"""Behavioral exploit-first verification toolkit for Harbor cybersecurity tasks.

Modules:
  - rubric: Two-tier behavioral grading (Tier 1 exploits gating reward, Tier 2 hygiene & core functionality diagnostics).
  - ai_runtime: Live Python execution prober for AI service vulnerabilities (e.g., /tmp key leaks, OpenAI role injection).
  - frontend_dom: Real Node/DOM exploit runner for Markdown/HTML XSS and URL-token password auto-login.
  - tf_iam_sim: Effective AWS Terraform/Terragrunt HCL2 + IAM policy simulator (catches hallucinated IAM conditions like
    `StringEquals: {aws:PrincipalAccount: "anonymous"}` and resolves module/for-expression refactors).
"""
