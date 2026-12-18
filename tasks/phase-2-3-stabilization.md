# Phase 2.3 Stabilization and Phase 3 Clinical Foundation

Source: `C:\Users\User\.codex\attachments\5dadff91-5446-4fe5-9c3e-3ccc509feca2\pasted-text.txt`

## Existing implementation

- Native FastAPI authentication, PostgreSQL RLS, patient scheduling, appointments, queue controls, notifications, and token-only public waiting room are implemented through Alembic revision `0013_seed_public_metadata`.
- English/Nepali public branding and owner-supplied clinic metadata are centralized.
- Doctor consultation and prescription routes are currently navigation placeholders; clinical tables are documented but not yet migrated.

## Prioritized work

1. Make PostgreSQL integration tests explicit and fail the mandatory CI job when the test database is unavailable.
2. Remove avoidable dynamic SQL, rerun Bandit and dependency checks, and document any registry/upstream limitations.
3. Add safe native PostgreSQL backup/restore runbook without weakening runtime RLS.
4. Add real PostgreSQL regression coverage for concurrency and cross-patient isolation.
5. Add the smallest vertical Phase 3 slice: encounter draft/finalization, released summary separation, and immutable prescription snapshots.
6. Add API schemas, authorization tests, patient-safe records, and focused frontend workflow coverage.

## Verification checklist

- [x] Repository, branch, remote, documentation, workflows, migrations, and tests audited.
- [ ] PostgreSQL tests execute with zero hidden skips.
- [ ] Ruff, Pyright, Bandit, pip check, pip-audit, frontend audit, and secret scan recorded.
- [ ] Appointment/queue concurrency tests use separate PostgreSQL connections.
- [ ] Backup and restore rehearsal completed only with explicit administrator authorization.
- [ ] Clinical API enforces doctor authorization, patient release rules, optimistic versioning, and immutable signed snapshots.
- [ ] Frontend clinical journey and printable prescription verified with synthetic accounts.

## Current test results

- `backend\.venv\Scripts\ruff.exe check app tests`: passed.
- `backend\.venv\Scripts\ruff.exe format --check app tests`: passed.
- `backend\.venv\Scripts\pyright.exe`: 0 errors.
- PostgreSQL test suite against `vinay_clinic_test`: 17 passed, 1 upstream Starlette/httpx deprecation warning.
- `backend\.venv\Scripts\bandit.exe -r app -ll`: no issues identified.
- `python -m pip check`: passed.
- `pip-audit`: not completed because outbound access to PyPI is blocked locally.
- Browser authentication matrix, concurrency suite, backup/restore rehearsal, and clinical journey remain incomplete.

## Known boundaries

- `vinay_clinic` is preserved and must not be migrated or modified.
- No real patient data, production backup, production deployment, payment, SMS, AI, or automated clinical decision support is in scope.
- Unconfirmed clinic hours, address details, treatment claims, and dosage defaults must not be invented.
