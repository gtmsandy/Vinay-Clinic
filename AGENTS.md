# Vinay repository instructions

- Use native Windows development with PostgreSQL 18, FastAPI, Next.js, and npm.
- `vinay_clinic` is preserved legacy data and must never be used for ordinary development or tests.
- Active development uses `vinay_clinic_dev`; integration tests use `vinay_clinic_test` only.
- Run Alembic only with `vinay_migrator`. The application uses `vinay_app`, which must remain non-superuser, non-owner, and `NOBYPASSRLS`.
- Never print passwords, native-auth secrets, TOTP secrets, recovery codes, or raw session tokens.
- Do not reset, stamp, drop, or mutate an incompatible database. Back up before any approved migration work.
