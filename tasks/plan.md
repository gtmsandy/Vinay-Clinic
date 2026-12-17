# Phase 2 Implementation Plan

Source: `C:\Users\User\.codex\attachments\919eec02-50bd-4a19-b00c-82d1b410b0aa\pasted-text.txt`

## Overview

Deliver the smallest complete Phase 2 slice for a single-doctor clinic: patient directory and walk-ins, configurable services/hours/availability, transactional appointments, check-in and queue controls, urgent requests, notifications, and responsive patient/doctor interfaces. Preserve native PostgreSQL/RLS/auth and defer Phase 3 clinical notes and prescriptions.

## Architecture decisions

- PostgreSQL remains the queue source of truth; no Redis or new service.
- Use one additive Alembic migration chain from `0004_runtime_readiness_privilege`.
- Store scheduling timestamps as UTC and derive clinic dates in `Asia/Kathmandu`.
- Use row locks plus unique constraints for slot capacity, check-in idempotency, and token allocation.
- Use polling for the first live queue UI; add WebSocket only if the existing app has a compatible path.
- Keep patient and doctor API surfaces separate and enforce actor/clinic ownership server-side.

## Task list

### Phase 2A — foundation and schema

- [ ] Verify doctor provisioning/MFA and baseline tests.
- [ ] Add Phase 2 schema, constraints, indexes, and RLS migration.
- [ ] Add state-transition and scheduling domain helpers with focused tests.

### Phase 2B — patient and scheduling slice

- [ ] Add doctor patient directory, duplicate warnings, and walk-in profile/appointment creation.
- [ ] Add services, clinic hours, doctor availability/exceptions, and available-slot API.
- [ ] Add patient profile editing for authorized linked records.

### Phase 2C — appointment and queue slice

- [ ] Add booking, cancellation, rescheduling, check-in, and history.
- [ ] Add token allocation, queue controls, wait estimates, and urgent approval.
- [ ] Add notification persistence and privacy-safe queue snapshots.

### Phase 2D — frontend integration

- [x] Add patient booking/history/queue views.
- [ ] Add doctor dashboard, directory, walk-in, schedule, and queue controls.
- [x] Add waiting-room display and polling/offline states.

### Checkpoints

- [x] Backend migration, RLS, and focused integration tests pass.
- [x] Frontend lint, typecheck, Vitest, and production build pass.
- [ ] Synthetic online, walk-in, urgent, conflict, and unauthorized flows execute.
- [ ] Documentation and Phase 2 status are updated without claiming backup/restore completion.

## Risks

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Schedule/timezone edge cases | High | UTC storage, explicit Kathmandu conversion, boundary tests |
| Concurrent booking/token allocation | High | PostgreSQL locks and unique constraints, integration tests |
| Patient data exposure | High | RLS, scoped queries, response allowlists, negative tests |
| Scope expansion into Phase 3 | Medium | no consultation notes, prescriptions, or clinical records in this phase |
