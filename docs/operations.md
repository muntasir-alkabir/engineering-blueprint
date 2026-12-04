# Production readiness and operational handoff

Use this as a review checklist, not a claim that the starter is a production application.

## Readiness

- Named owner, support path and escalation procedure.
- User-facing service objectives (availability/latency) with measurable indicators.
- Authentication, authorization and data boundaries tested for intended users.
- Load/concurrency limits, timeouts, saturation behavior and dependency failure handling tested.
- Structured logs, request correlation and useful metrics; no credentials/customer content by default.
- Alerts identify actionable symptoms, route to an owner and link to a runbook.
- Backups have retention/ownership defined and a restore rehearsal, not just a backup checkbox.
- Budget alerts, resource limits, scale limits and a cleanup/expiry plan for demos.
- External dependencies, quota constraints and regional/data-processing restrictions documented.

## Release record

For each deployment capture:

| Field | Record |
|---|---|
| Approved environment | Explicit account/subscription/project and resource scope |
| Identity | Actual build, deploy and runtime identities |
| Artifact | Commit and immutable image/package digest |
| Change preview | Reviewed plan/change-set/what-if output and important differences |
| Approval | Responsible reviewer and decision |
| Verification | Readiness, intended user access, real functional checks and persistence |
| Rollback | Previous artifact/configuration and recovery procedure |
| Irreversible changes | Data migrations, deletions and separate recovery steps |

Re-check identity/scope in the deployment job. Avoid time-of-check/time-of-use assumptions.
Smoke-test the deployed artifact and live routing; a successful deploy command alone is insufficient.
Separate infrastructure, data migration and application rollback.

## Incident response

1. Assess user impact and contain unsafe changes.
2. Preserve relevant evidence without logging secrets; identify the owner and timeline.
3. Roll back or mitigate using the reviewed runbook; communicate status.
4. Verify recovery from the user's path and reconcile data if needed.
5. Write a blameless review with root causes, contributing conditions and owned follow-up actions.

## Handoff

Provide a short system diagram, environment inventory, access process, exact operating commands,
demo/business acceptance results, known limitations, recurring costs and cleanup responsibility.
Do not label an environment customer-ready if browser sign-in or authorization remains unverified.

Reference: [Google SRE production-readiness approach](https://sre.google/sre-book/evolving-sre-engagement-model/).
