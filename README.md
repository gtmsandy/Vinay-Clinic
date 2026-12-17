# Vinay — Ayurvedic Clinic Management & Patient Care Platform

**Vinay** is a bilingual (English / Nepali), privacy-first Ayurvedic clinic management and patient care web application / PWA tailored for clinics in Nepal (`Asia/Kathmandu`, `NPR`).

> **Current Status:** Phase 2 scheduling foundation is implemented and under verification. The application is not production-ready; clinical workflows, operational backup/restore, and production integrations remain deferred or blocked.

---

## Architecture Highlights (Non-Containerized)

- **Frontend:** Next.js 16 App Router (TypeScript strict), Tailwind CSS v4, shadcn/ui, Lucide icons, TanStack Query, React Hook Form + Zod, `next-intl` (`en` / `ne`), native cookie-session authentication, Vitest, Playwright, `npm`.
- **Backend:** FastAPI modular monolith (Python, Pydantic v2, SQLAlchemy 2, `psycopg` v3, Alembic), Ruff, Pyright, Pytest, Bandit, `pip-audit`.
- **Database:** Native **PostgreSQL 18** with separate `vinay_migrator` (DDL) and `vinay_app` (`NOBYPASSRLS`) roles plus PostgreSQL Row-Level Security (`FORCE ROW LEVEL SECURITY`) with transaction-local `SET LOCAL` context.
- **No Docker / Redis / Celery / MinIO:** Built natively for lightweight 8 GB RAM Windows development and non-containerized production hosting.

---

## OneDrive Synchronization Warning

This repository currently lives inside `OneDrive\Desktop\Clinic`. Cloud file sync clients can lock or slow down `frontend/node_modules/`, `backend/.venv/`, `.next/`, and `.git/` objects during builds and tests.

**Recommended (without moving files automatically):**
1. Pause OneDrive syncing during heavy `npm install`, `pytest`, or `next build` runs, **or**
2. Exclude `node_modules`, `.venv`, `.next`, and test output directories via OneDrive settings (or move the workspace outside OneDrive manually if authorized).
3. Never store private medical uploads (`PRIVATE_STORAGE_DIR`) or database backups inside a cloud-synced folder.

---

## Local Prerequisites (Windows)

- **PostgreSQL 18** (native service running on `localhost:5432`)
- **Node.js** (`v26.x`) and **npm** (`11.x`)
- **Python** (`3.14.x` or `3.13.x`)

---

## Quick Start (PowerShell)

See `scripts/` for non-destructive helper scripts:

```powershell
# 1. Inspect database setup SQL and prepare isolated backend/.venv + frontend dependencies
.\scripts\setup-dev.ps1

# 2. Run Alembic migrations (uses DATABASE_MIGRATOR_URL)
cd backend
.\.venv\Scripts\Activate.ps1
alembic upgrade head
cd ..

# 3. Start Backend (Terminal 1) -> http://localhost:8000
.\scripts\start-backend.ps1

# 4. Start Frontend (Terminal 2) -> http://localhost:3000
.\scripts\start-frontend.ps1
```

### Testing & Verification Commands (Run Sequentially on 8 GB RAM)

```powershell
.\scripts\test-backend.ps1
.\scripts\test-frontend.ps1
```

### PostgreSQL Provisioning (one-time administrator action)

The application uses the dedicated PostgreSQL 18 database `vinay_clinic_dev`. The legacy `vinay_clinic` database is preserved and must not be used by ordinary development. Automated tests use `vinay_clinic_test`. The runtime role must not own tables or bypass RLS. Do not put passwords in this repository.

In a normal PowerShell terminal, ask your PostgreSQL administrator to run `scripts/init-db.sql` after replacing only its two password placeholders, then configure `backend/.env` from `.env.example`. The administrator must create `vinay_clinic_dev` and `vinay_clinic_test` owned by `vinay_migrator`, create `vinay_app` with `NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT`, and grant `vinay_app` only schema/table permissions required by the migration.

Then run:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
alembic upgrade head
alembic current
cd ..
```

For the isolated RLS suite, provision a separate `vinay_clinic_test` database with the same roles, set both database URLs to it in the test environment, and run `pytest -q`. Never use the PostgreSQL superuser for application or RLS tests.

---

## Native Authentication

Patient accounts use Nepal phone numbers plus Argon2id passwords. Doctor accounts are provisioned privately with `python -m app.scripts.provision_doctor` and require TOTP MFA. Sessions are opaque, hashed in PostgreSQL, stored in HttpOnly cookies, rotated on login, and revoked on logout. See [docs/CLERK_SETUP.md](docs/CLERK_SETUP.md) for the native authentication and MFA guide; the filename is retained for historical link compatibility.

The API route listing command is:

```powershell
cd backend
.\.venv\Scripts\python.exe -c "from app.main import app; print('\n'.join(sorted(app.openapi()['paths'])))"
```

Health URLs are `/api/v1/health/live` and `/api/v1/health/ready`; Swagger is `/docs` in development only.
