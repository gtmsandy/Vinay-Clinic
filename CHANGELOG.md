# Changelog — Vinay

## Phase 2.3 stabilization — 2026-12-18
- Replaced Bandit-flagged dynamic scheduling filters with bound-parameter SQL predicates.
- Updated test cookie handling for supported TestClient usage; the remaining warning is upstream Starlette/httpx compatibility.
- Made development database defaults explicit and hardened the native backup script with an administrative-role check, checksum, and metadata sidecar.
- Added the Phase 2.3/Phase 3 implementation plan and recorded honest verification boundaries.

## Phase 2.1 frontend/integration slice — 2026-12-18
- Added authenticated patient booking, appointment history, cancellation/rescheduling controls, bilingual labels, and notification read actions.
- Added doctor directory lookup and appointment/check-in/call notification generation.
- Added token-only public waiting-room API/page with five-second visible-tab polling and privacy-safe response fields.
- Fixed unrelated-patient profile lookup and advanced the migration head to `0010_waiting_room_public_read` on dev/test.

## [0.1.0-phase1] — 2026-12-15 (In Progress)
### Changed
- **Architecture Revision (Phase 1A):** Removed all Docker, Docker Compose, WSL, Redis, Celery, MinIO, and container-scanner requirements in favor of native Windows development (PostgreSQL 18, FastAPI, Next.js 16, npm) and PostgreSQL-backed background jobs.
- **Authentication Revision (Phase 1.2):** Superseded Clerk with native Argon2id password authentication, opaque PostgreSQL-backed HttpOnly sessions, CSRF tokens, and application-managed TOTP MFA.
### Added
- Phase 0 architecture, PRD, reference analysis, database schema, RBAC matrix, threat model, API guide, design system, and ADRs (`0001`–`0003`).
- Phase 1 repository foundation, FastAPI modular backend, PostgreSQL 18 roles & RLS baseline, optional Nepal SMS adapter, Next.js 16 bilingual PWA foundation, PowerShell scripts, and non-containerized GitHub Actions CI.
# Phase 2 foundation slice

- Added migration revisions `0005_phase2_scheduling_queue` and `0006_mfa_bootstrap_session`.
- Added RLS-protected patient directory, walk-in profile, scheduling, appointment, queue, urgent-request, and notification APIs.
- Added first-time privileged-user MFA bootstrap so provisioned doctors can enroll before normal MFA-gated operations.
- Added patient visit polling and doctor queue-control interfaces.
