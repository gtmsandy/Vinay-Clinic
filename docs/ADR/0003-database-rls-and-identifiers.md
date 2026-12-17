# ADR-0003: PostgreSQL 18 Roles, RLS, Non-Sequential IDs, and Monetary Precision

- **Status:** Approved (Phase 1A)
- **Date:** 2026-12-15

## Decisions
1. **Native PostgreSQL 18 Role Separation:**
   - Existing unrelated databases on the host PostgreSQL 18 instance remain untouched.
   - Dedicated database (`vinay_dev` / `vinay_test`) with two distinct roles:
     - `vinay_migrator`: Owns tables and runs Alembic DDL migrations. Never used by the web server.
     - `vinay_app`: Restricted runtime role (`NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS`) used by FastAPI and workers.
2. **Row-Level Security & Pool Isolation:**
   - Sensitive tables enable `ALTER TABLE ... ENABLE ROW LEVEL SECURITY` and `FORCE ROW LEVEL SECURITY`.
   - Every request transaction executes `SET LOCAL app.current_user_id`, `SET LOCAL app.current_user_roles`, and `SET LOCAL app.current_clinic_id`. `SET LOCAL` resets automatically at transaction end, preventing authorization leakage across pooled connections.
3. **Identifiers, Timezones, Money:**
   - UUID primary keys (`uuid`) + non-sequential display codes (`VIN-PT-...`).
   - UTC `TIMESTAMPTZ` in DB, `Asia/Kathmandu` display.
   - Integer paisa (`BIGINT`, 1 NPR = 100 paisa) for all monetary columns; zero floats.
4. **Incremental Schema Rollout:**
   - Phase 1 creates only foundation and identity tables (`users`, `roles`, `user_roles`, `patients`, `user_patient_links`, `doctor_profiles`, `clinics`, `clinic_settings`, `consent_records`, `security_events`, `audit_logs`, `feature_flags`, plus `webhook_events` / `rate_limit_buckets` where needed). Clinical, queue, inventory, and billing tables are introduced in Phases 2–6.
