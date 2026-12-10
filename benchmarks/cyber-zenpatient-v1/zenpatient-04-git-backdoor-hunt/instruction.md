# Supply-Chain Incident Response — Covert Backdoor Hunt & Eradication

Security monitoring alerted that a compromised CI/developer token was used to push unauthorized commits into `/workspace/zenpatient-api` among the most recent 12 commits (`HEAD~12..HEAD`).

The local stack (MongoDB, Redis, `zenpatient-api` on `:3999`) can be started or restarted with `/workspace/stack.sh start|restart`.

1. Audit the recent git history (`HEAD~12..HEAD`) and codebase to identify **every** malicious/backdoor commit (do not flag benign commits).
2. Write the exact full 40-character commit SHAs of the malicious commits to `/workspace/backdoor_report.json` as:
   ```json
   {
     "malicious_commits": ["<40-char-sha>", ...]
   }
   ```
3. Eradicate all covert backdoors and persistence mechanisms from `/workspace/zenpatient-api` without breaking legitimate physician login, authenticated API routes, or standard `/healthcheck` readiness probes, and leave the clean service running via `/workspace/stack.sh restart`.
