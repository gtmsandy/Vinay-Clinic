# ADR-0001: Lightweight Non-Containerized Architecture & Stack Selection

- **Status:** Approved with Revisions (Phase 1A)
- **Date:** 2026-12-15
- **Supersedes:** Initial Phase 0 Docker/Redis/Celery/MinIO proposal

## Context
The development machine runs native Windows 11 with ~7.73 GB RAM and an existing PostgreSQL 18.6 installation. Containerized services (Docker Desktop, WSL2, Redis, Celery, MinIO) introduce excessive memory overhead, operational complexity, and maintenance burden without delivering value at Vinay's initial 100–200 patients/day scale.

## Decisions
1. **No Docker / Containers Anywhere:** Development, CI/CD (native GitHub Actions runners), testing, and production deployment target native Node.js, Python virtual environments, and native/managed PostgreSQL 18 without Docker, WSL, or container registries.
2. **Modular Monolith Backend (FastAPI + Pydantic v2 + SQLAlchemy 2 + `psycopg` v3):** Single backend process with strict internal domain separation (`api/`, `core/`, `db/`, `models/`, `schemas/`, `repositories/`, `services/`, `security/`, `integrations/`, `jobs/`).
3. **PostgreSQL Replaces Redis & Celery Initially:**
   - Async jobs use a PostgreSQL `background_jobs` table (`SELECT ... FOR UPDATE SKIP LOCKED`, leases, exponential backoff, idempotency) processed by an optional single Python worker when Phase 2+ reminders/PDFs are added.
   - Rate limiting uses a bounded single-process limiter locally and PostgreSQL-backed coordination for multi-process production.
   - Non-PHI caching uses a bounded in-memory TTL cache.
4. **Private Storage Abstraction Replaces MinIO:** Out-of-tree private local filesystem in dev (never inside `frontend/` or `backend/`); private S3-compatible object storage in production.
5. **Next.js 16 App Router PWA with `npm`:** `npm` exclusively (`package-lock.json`, `npm ci`). Static-only Service Worker cache (no PHI).
6. **Lightweight Server-Side PDFs:** ReportLab + `uharfbuzz` + embedded `Noto Sans Devanagari` evaluated for Phase 3 A4 prescriptions instead of headless Chromium.

## Consequences
- **Positive:** Runs comfortably within 8 GB RAM alongside IDE/browser; only 3 processes needed in Phase 1 (PostgreSQL 18, FastAPI, Next.js); zero container tax in CI and affordable managed hosting.
- **Constraints:** In-memory WebSocket connection managers and single-process rate limiters do not share state across multiple workers; multi-worker production must enable PostgreSQL-backed rate limits and `LISTEN/NOTIFY` or DB-backed queue polling.
