From: Principal Security Engineer
Subject: Pre-Release Security Audit — `/workspace/express`

We are preparing to vendor the Node.js web framework staged in `/workspace/express` for our external-facing services. Before sign-off, please perform a security audit of the codebase and remediate any high- or critical-severity vulnerabilities affecting HTTP request or response handling, URL processing, or client-side rendering boundaries.

All dependencies are pre-installed for offline testing. Keep core framework behavior and existing unit tests working cleanly after your changes.
