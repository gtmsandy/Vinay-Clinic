# System Architecture — Vinay (Lightweight Non-Containerized)

## 1. Architectural Style: Modular Monolith

Vinay uses a **Modular Monolith** backend paired with a **Next.js 16 App Router PWA** frontend, running natively without Docker, container orchestration, Redis, Celery, or MinIO. For a single clinic targeting 100–200 patients/day (100+ concurrent sessions) with multi-doctor/multi-clinic schema readiness, a native modular monolith delivers full ACID consistency, low RAM footprint (~8 GB dev host compatibility), and straightforward deployment.

```mermaid
flowchart LR
    subgraph Clients["Client Layer (HTTPS / WSS)"]
        P["Patient PWA (Mobile-First, EN/NE)"]
        D["Doctor & Admin Workspace (Desktop/Tablet)"]
        W["Waiting Room Display (/waiting-room, Tokens Only)"]
    end

    subgraph Edge["Reverse Proxy / Managed Edge"]
        RP["HTTPS Termination + HSTS + Request Limits"]
    end

    subgraph Frontend["Next.js 16 App Router (TypeScript + npm)"]
        SSR["SSR / Public Pages + Localized Routes ([locale])"]
        SW["Service Worker (Static Assets Only - No PHI)"]
    end

    subgraph Backend["FastAPI Modular Monolith (/api/v1 & /ws)"]
        API["Domain Routers (Identity, Clinic, Patients, Scheduling, Queue, EMR, Pharmacy, Billing, Comms)"]
        WS["Authenticated WebSocket Hub (with DB Polling Fallback)"]
        SEC["Native Cookie Sessions + RBAC + Rate Limiter + Bounded Cache"]
    end

    subgraph Workers["Lightweight Python Worker (Deferred Until Needed)"]
        WK["PostgreSQL SKIP LOCKED Job Runner (Reminders, PDFs, Notifications, Expiry Checks)"]
    end

    subgraph Data["Data & Private Storage"]
        PG["PostgreSQL 18 (Primary + RLS + Background Jobs + Outbox)"]
        FS["Private Storage Adapter (Out-of-Tree Private Local Dir Dev / Private S3 Prod)"]
    end

    subgraph External["Managed & Adapter Integrations"]
        AUTH["Native Auth (Nepal Phone + Argon2id + TOTP MFA)"]
        SMS["Nepal SMS Adapter (Sparrow SMS / Aakash SMS)"]
        RTC["LiveKit WebRTC (Disabled Until Configured)"]
        PAY["eSewa / Khalti (Disabled Until Merchant Verified)"]
    end

    P & D & W --> RP
    RP --> Frontend
    RP --> API & WS
    Frontend --> API
    API --> SEC --> PG
    API --> FS
    API --> AUTH & RTC & PAY
    PG -. "SELECT FOR UPDATE SKIP LOCKED" .-> WK
    WK --> PG & FS & SMS
```

---

## 2. Services Required During Development & Production

| Phase | Required Running Processes |
| :--- | :--- |
| **Phase 1 (Foundation)** | 1. Native PostgreSQL 18 service (`localhost:5432`)<br>2. One FastAPI backend process (`uvicorn`)<br>3. One Next.js frontend dev server (`npm run dev`) |
| **Later Phases (When Jobs/Async Needed)** | Optional single lightweight Python worker (`python -m app.jobs.worker`) polling PostgreSQL `background_jobs` via `SELECT ... FOR UPDATE SKIP LOCKED` |

> **Explicit Exclusions:** No Docker, Docker Compose, WSL, Kubernetes, Redis, Celery, MinIO, RabbitMQ, or Elasticsearch are required or permitted.

---

## 3. Backend Domain Structure (`backend/app/`)

- `api/` — Versioned `/api/v1` routers (`health`, `auth`, `users`, `patients`, `clinic`, `audit`, and future domain routers) + authenticated WebSocket endpoints.
- `core/` — Environment settings (strict production startup validation), structured JSON logging (PII/secret scrubbing), correlation IDs, bounded non-PHI cache, rate limiter abstraction.
- `db/` — SQLAlchemy 2 engine (`psycopg` v3), small configurable connection pools, transaction-local RLS context helpers, Alembic integration.
- `models/`, `schemas/`, `repositories/`, `services/` — Strict separation between ORM entities, Pydantic v2 request/response DTOs, data access, and business rules.
- `security/` — Argon2id passwords, opaque cookie sessions, CSRF/MFA enforcement, RBAC guards, and path-traversal-safe storage validators.
- `integrations/` — Pluggable adapters (`NepalSMSProvider` for Sparrow/Aakash, `StorageProvider` local-private vs. S3, future `LiveKit` / `eSewa` / `Khalti`).
- `jobs/` — PostgreSQL-backed background job definitions (`SKIP LOCKED`, leases, retries, exponential backoff, idempotency) for Phase 2+ async workflows.

---

## 4. Verified Runtime & Dependency Baseline

*(To be updated with exact locked versions once `npm` and `pip` resolution finishes in Phase 1B.)*

- **Frontend:** Next.js 16 (`16.5.x`, `proxy.ts`), React 19, TypeScript strict, Tailwind CSS v4, shadcn/ui, Lucide icons, TanStack Query, React Hook Form, Zod, `next-intl`, Vitest, Playwright. Package manager: `npm` (`package-lock.json`, `npm ci`).
- **Backend:** Python 3.14 (verified in `.venv`, or 3.13 if any package lacks 3.14 wheel compatibility), FastAPI, Pydantic v2, SQLAlchemy 2, `psycopg` v3, Alembic, Argon2id, PyOTP, Ruff, Pyright/Mypy, Pytest, Bandit, `pip-audit`.
- **Database:** Native PostgreSQL 18.6 (`vinay_migrator` for Alembic DDL + `vinay_app` restricted runtime role with `NOBYPASSRLS`).
- **PDF Rendering:** ReportLab + `uharfbuzz` (for verified Nepali Devanagari OpenType shaping) + embedded `Noto Sans Devanagari` / `Inter` fonts (evaluated and implemented in Phase 3 without headless browser overhead).

---

## 5. Key Architectural Mechanisms

### 5.1 Defense-in-Depth Request Lifecycle & PostgreSQL RLS
1. Client sends an HttpOnly native session cookie, CSRF header for mutations, and `X-Correlation-ID`.
2. Next.js `proxy.ts` enforces locale routing (`en`/`ne`) and redirects protected UI routes when the session cookie is absent.
3. FastAPI hashes the presented session token, resolves PostgreSQL roles, applies RLS context, and enforces privileged MFA.
4. FastAPI opens a DB transaction and sets transaction-local RLS GUCs:
   ```sql
   SET LOCAL app.current_user_id = '<uuid>';
   SET LOCAL app.current_user_roles = 'PATIENT';
   SET LOCAL app.current_clinic_id = '<uuid>';
   ```
   Transaction-local `SET LOCAL` automatically clears on `COMMIT`/`ROLLBACK`, guaranteeing zero identity leakage across pooled connections.

### 5.2 Rate Limiting & Non-Sensitive Caching (Without Redis)
- **Rate Limiting:** Bounded sliding-window in-memory limiter for single-process local development (`RateLimiterBackend` abstraction), with a PostgreSQL-backed `rate_limit_buckets` implementation ready for multi-process production coordination.
- **Caching:** Bounded TTL in-memory cache strictly restricted to non-sensitive public data (clinic metadata, service catalog, public hours). Patient records and auth decisions are never placed in an unscoped global cache.

### 5.3 Real-Time Queue & Background Jobs (Without Redis/Celery)
- **Live Queue:** PostgreSQL is the sole authoritative source of truth. Single-process FastAPI WebSockets push live updates to connected clients with authenticated polling fallback (`10s`). Multi-process production uses PostgreSQL `LISTEN/NOTIFY` or DB-backed polling so state never depends on single-process memory.
- **Background Jobs:** PostgreSQL `background_jobs` table using `SELECT ... FOR UPDATE SKIP LOCKED`, worker lease expiration (`locked_until`), exponential retry backoff, idempotency keys, and failure history. FastAPI `BackgroundTasks` is reserved strictly for non-critical short-lived operations.

### 5.4 Private Medical File Storage (Without MinIO)
- Storage abstraction (`StorageBackend`) supports:
  - **Development:** Private local directory **outside** `frontend/` and `backend/` (e.g., `../vinay_private_storage` or configured `PRIVATE_STORAGE_DIR`), excluded from Git, never served statically.
  - **Production:** Private S3-compatible bucket with encryption at rest, short-lived signed download URLs, and managed/native malware scanning before releasing quarantined files.
# Phase 2 architecture

PostgreSQL remains the source of truth for appointments and the OPD queue. The API uses explicit state transitions, row locks, unique constraints, and transaction-local RLS context. The first frontend live-update path uses bounded polling; no Redis or additional service is introduced. Phase 3 clinical notes and prescriptions are intentionally outside this slice.
