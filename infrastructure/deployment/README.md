# Non-Containerized Production Deployment Architecture — Vinay

> **Note:** Per Phase 1A architectural decision, Vinay uses **zero Docker, zero Kubernetes, and zero container runtimes** in development, CI, and production.

## Target Production Topology (Non-Containerized)

1. **Frontend (Next.js 16):**
   - Managed Node.js hosting (e.g., Vercel or a managed Node.js VPS behind Nginx/Caddy with systemd) running `npm ci && npm run build && npm run start`.
2. **Backend (FastAPI + Uvicorn/Gunicorn):**
   - Managed Python PaaS (e.g., Render/Railway/Fly native Python buildpack or Linux VPS with systemd + Uvicorn workers behind Nginx/Caddy TLS).
   - Startup enforces strict production env validation (`ENVIRONMENT=production` requires real Clerk JWKS/Issuer, `REQUIRE_PRIVILEGED_MFA=true`, non-wildcard `CORS_ALLOWED_ORIGINS`, `ENABLE_API_DOCS=false`, and private S3 storage).
3. **Database (Managed PostgreSQL 18):**
   - Private network access only (never publicly exposed `5432`).
   - Automated daily encrypted backups + point-in-time recovery.
   - Separate `vinay_migrator` (migrations only) and `vinay_app` (`NOBYPASSRLS`) roles.
4. **Background Worker (Phase 2+):**
   - Single native Python systemd/worker process executing `python -m app.jobs.worker` against PostgreSQL `SELECT ... FOR UPDATE SKIP LOCKED`.
5. **Private Medical Storage:**
   - Private S3-compatible bucket (encryption at rest, public access blocked, short-lived signed download URLs, malware scanning prior to releasing quarantined uploads).

*(Hosting provider selection, region latency checks from Nepal, and cost sign-off occur in Phase 8 prior to pilot.)*
