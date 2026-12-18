# Implementation Progress — Vinay

## Current Phase: Phase 2 — In Progress

Phase 1.2 replaced the prior external-auth scaffold with native authentication. Phase 1.4 completed the approved local foundation on PostgreSQL 18 using separate `vinay_clinic_dev` and `vinay_clinic_test` databases. Phase 2 now has an additive scheduling/queue schema, secured backend APIs, and initial patient/doctor queue interfaces. Legacy `vinay_clinic` remains preserved.

| Phase | Name | Status | Summary |
| :---: | :--- | :--- | :--- |
| **0** | Discovery & Architecture | Approved with Revisions | Environment audited, reference analysis documented, PRD/schema/RBAC/threat model/API/design system created. Revised in Phase 1A to remove all Docker/Redis/Celery/MinIO dependencies. |
| **1** | Foundation | Complete (1A–1G) | Native Windows dev (PostgreSQL 18 + FastAPI + Next.js 16 + npm + native cookie sessions + RLS). No Docker/containers. |
| **2** | Scheduling & Queue | In Progress (2A–2H) | Patient/walk-in registration, appointments, doctor availability, live tokens, polling queue, urgent priority, and notifications are implemented incrementally. |
| **3** | Clinical Workflow | Pending | Pre-visit intake, consultations, Ayurvedic assessment, private vs. released notes, immutable Rx + ReportLab/uharfbuzz A4 PDF, follow-ups. |
| **4** | Patient Care | Pending | 4-tab patient portal, family links/consents, timeline, medicine timetable/adherence, private report uploads, PWA. |
| **5** | Clinic Operations | Pending | NPR billing/invoices/receipts/refunds, optional pharmacy batch inventory & FEFO dispensing, analytics. |
| **6** | Communication & Optional Services | Pending | Availability-enforced messaging, PostgreSQL `SKIP LOCKED` notification worker, feature-flagged Panchakarma, optional LiveKit RTC adapter. |
| **7** | Security & QA | Pending | OWASP ASVS/ZAP/Semgrep/Gitleaks audit, RLS negative tests, k6 100-session load test, axe/Lighthouse, native `pg_dump`/`pg_restore` drill. |
| **8** | Deployment & Pilot | Pending | Non-containerized staging & prod configs, monitoring, runbooks, user guides, synthetic pilot readiness sign-off. |

## Phase 1.4 verification snapshot

- VERIFIED: native-auth source path, Argon2id password primitive, opaque HttpOnly sessions, CSRF token support, TOTP enrollment/verification endpoints, frontend login forms, npm install, frontend lint/typecheck/Vitest/build, backend pytest unit/API checks, Ruff, and Pyright.
- VERIFIED: local homepage and Swagger browser rendering; `/api/v1/health/live` 200, `/openapi.json` 200, `/docs` 200; no active Clerk or webhook routes in the live OpenAPI route set.
- VERIFIED: `backend/.env` targets `vinay_clinic_dev`, native CSRF/MFA secrets are configured, both dev/test are at Alembic `0004_runtime_readiness_privilege`, runtime/migrator roles connect, `vinay_app` owns no tables, and the exact three roles exist in both databases.
- VERIFIED: 16 backend tests pass, including real PostgreSQL RLS isolation and role-escalation checks; synthetic patient registration/login/session/logout passes; live frontend homepage and Swagger render; liveness/readiness return 200.
- VERIFIED: legacy `vinay_clinic` was not migrated or modified. Backup creation was attempted but PostgreSQL FORCE RLS requires an administrator/bypass-RLS backup role for a complete `pg_dump`; no restore drill was claimed.
- DEFERRED: real SMS, production storage scanning, payments, calling, deployment, and all Phase 2 clinical workflows.

## Phase 2 implementation snapshot

- VERIFIED: Alembic revisions `0005_phase2_scheduling_queue` through `0013_seed_public_metadata` applied to dev and test; backend security/regression tests pass against `vinay_clinic_test`; Ruff formatting/check and Pyright pass; frontend lint, typecheck, Vitest, and production build pass.
- VERIFIED: disposable synthetic doctor first-login/MFA-enrollment/TOTP/workspace flow and complete online booking → check-in → call → start → complete flow passed; all synthetic records were removed.
- VERIFIED: patient booking/history UI, authenticated cancellation/rescheduling controls, in-app notification list/read action, and token-only `/[locale]/waiting-room` polling page compile and pass frontend regression checks.
- IMPLEMENTED BUT UNVERIFIED: patient directory and walk-ins, urgent approval, full authenticated browser workflows, and PostgreSQL concurrency scenarios.
- VERIFIED: PostgreSQL RLS and least-privilege table grants exist for all Phase 2 tables; token allocation uses a locked per-clinic/per-day counter rather than `COUNT(*) + 1`; appointment idempotency and overlap checks are server-side.
- BLOCKED: complete authenticated browser workflow evidence and full PostgreSQL concurrency suite remain unverified; no active doctor account is provisioned in the local dev database. Complete backup/restore remains blocked by forced RLS requiring an administrative backup role.
- DEFERRED: Phase 3 clinical consultation notes, prescriptions, payments, SMS/email/push delivery, and cross-process WebSocket broadcasting.

## Phase 2.3 stabilization snapshot

- VERIFIED: bound-parameter scheduling queries remove the two previous low-confidence Bandit SQL findings; Bandit now reports no issues.
- VERIFIED: 17 PostgreSQL-backed tests pass against `vinay_clinic_test`; Ruff and Pyright pass; `pip check` passes; test cookie deprecation warnings are resolved.
- IMPROVED: development defaults point to `vinay_clinic_dev`; `scripts/backup-database.ps1` requires an explicitly supplied administrative role and writes SHA-256 metadata outside the repository.
- BLOCKED: pip-audit/npm audit network access, full authenticated browser matrix, real PostgreSQL concurrency suite, and administrator-authorized backup/restore rehearsal remain incomplete.
- DEFERRED: Phase 3 clinical encounters, prescriptions, released records, and medicine schedules remain unimplemented pending the Phase 2 completion gate.
