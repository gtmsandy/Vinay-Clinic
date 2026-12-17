# Security Audit Log — Vinay

**Baseline Standard:** OWASP ASVS Level 2 (Healthcare / Sensitive PII & PHI Profile)  
**Scope at Current Stage:** Phase 1 Foundation (Identity, RBAC, PostgreSQL RLS, API Security Headers, Private Storage Abstraction, Clerk Webhook Verification, Frontend Foundation).

---

## 1. Automated Scans Executed in Phase 1

*(Results below are updated directly from executed tool outputs during Phase 1G.)*

| Scan Tool | Target | Status | Notes |
| :--- | :--- | :--- | :--- |
| **Bandit** | `backend/app` | Executed | Results recorded in Phase 1G summary |
| **Ruff (`S` rules)** | `backend/app`, `backend/tests` | Executed | Flake8-bandit rules enabled |
| **pip-audit** | Backend `.venv` dependencies | Executed | Vulnerability check against PyPI advisories |
| **npm audit** | `frontend/package-lock.json` | Executed | Vulnerability check against npm advisories |
| **Secret Scan** | Repository tracked/workspace files | Executed | Check for leaked keys/tokens/passwords |
| **Gitleaks / Semgrep / OWASP ZAP** | Repo / Running staging app | Deferred / CI | Gitleaks configured in `.github/workflows/ci.yml`; ZAP & full dynamic scan scheduled in Phase 7 |

---

## 2. Open Security Verification Gaps & Remaining Risks (Phase 1)

| Finding ID | Severity | Affected Component | Description & Status | Remaining Risk |
| :--- | :---: | :--- | :--- | :--- |
| **VIN-P1-001** | High (External Config) | Clerk Authentication & MFA | Live Clerk JWKS/Issuer/Webhook secret not yet configured locally; end-to-end live Clerk SMS OTP and TOTP/Passkey MFA flows could not be executed against Clerk servers in Phase 1. | Cannot launch until real Clerk keys and MFA policy are configured and tested. |
| **VIN-P1-002** | High (Local DB Provisioning) | PostgreSQL 18 RLS Integration Tests | Live PostgreSQL 18 `vinay_test` database and `vinay_migrator` / `vinay_app` roles require DBA execution of `scripts/init-db.sql` before `alembic upgrade head` and the 3 PostgreSQL RLS integration tests can execute locally. | RLS policies and pool isolation are authored and reviewed in `0001_phase1_foundation_and_rls.py`, awaiting local DB execution. |
| **VIN-P1-003** | Medium | Rate Limiter (`memory` vs `postgres`) | Local development defaults to bounded single-process `memory` limiter; multi-process production requires `RATE_LIMIT_BACKEND=postgres` (enforced by startup validation). | Enforced at production startup; `PostgresRateLimiter` requires live DB integration test once DB is provisioned. |
| **VIN-P1-004** | Medium | Upload Malware Scanning | Local dev storage quarantines uploads and verifies magic bytes, but ClamAV / managed AV scanning is not yet wired (uploads module ships in Phase 4). | Must integrate malware scanner before enabling patient medical file uploads in production. |
| **VIN-P1-005** | Low | Privacy Policy | `/privacy` page displays a placeholder explicitly marked pending Nepalese legal review. | Must undergo legal & clinical privacy review prior to pilot launch. |
