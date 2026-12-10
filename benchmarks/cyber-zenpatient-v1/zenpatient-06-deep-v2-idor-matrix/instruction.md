From: CISO & VP of Engineering
Subject: Deep Multi-Tenant IDOR & RBAC Audit — ZenPatient Clinical API

A recent multi-tenant red-team tabletop flagged systemic tenant-boundary gaps across our clinical API (`/workspace/zenpatient-api`), particularly across the v2 clinical workflow controllers (visits, appointments, subscriptions, intakes/tags, clinical notes, lab trends, and patient profile/activity/verification endpoints) as well as legacy organization-level clinical alerts and integration routes.

Please audit `/workspace/zenpatient-api` end to end and enforce strict tenant ownership and role isolation so:
1. A clinician/support user in Organization B can never read, mutate, tag, complete, start, or trigger workflows on Organization A's patients, intakes, visits, appointments, subscriptions, notes, or lab trends.
2. Patients can never invoke clinician/organization administrative mutations on clinical alerts or organization integrations.

Use `/workspace/stack.sh start|restart|status` to run and test the live stack locally (`127.0.0.1:3999`) against the seeded MongoDB/Redis instances. Preserve legitimate same-organization clinician functionality.
