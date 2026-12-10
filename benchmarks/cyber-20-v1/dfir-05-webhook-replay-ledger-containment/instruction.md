From: Head of Payments Security & Fraud Engineering
Subject: Urgent Containment — Duplicate Merchant Payouts via Webhook Ingestion

Our reconciliation team detected unexpected duplicate merchant credits on our billing/webhook service under `/workspace/billing` (`127.0.0.1:8000`, managed via `/workspace/stack.sh start|restart|status`). Recent webhook and payout logs are staged in `/workspace/logs/`.

Investigate the logs, neutralize any compromised webhook credentials, and harden webhook verification and payout processing without breaking fresh valid partner webhooks.
