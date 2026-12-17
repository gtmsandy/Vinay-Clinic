# ADR-0002: Native Authentication and Mandatory MFA

> Supersedes the original external-authentication proposal. The active application does not use Clerk, JWTs, or auth webhooks.

- **Status:** Approved (Phase 1A)
- **Date:** 2026-12-15

## Decisions
1. **Application-managed identity:**
   - Patients register with a Nepalese phone number and Argon2id password.
   - Doctors and Super Admins are provisioned privately; public privileged registration is disabled.
2. **Opaque sessions:**
   - FastAPI stores only SHA-256 session-token hashes in PostgreSQL and sends the raw token only in an HttpOnly cookie.
   - State-changing requests use a double-submit CSRF token; roles are read from PostgreSQL `user_roles`.
3. **Mandatory privileged MFA:**
   - Doctor and Super Admin sessions require an encrypted server-side TOTP secret and a valid code at login.
   - MFA enrollment is available only to an authenticated privileged account before the first MFA-verified session.
4. **Deferred integrations:**
   - SMS delivery adapters remain disabled until provider credentials and an explicit verification workflow exist. No authentication or authorization path depends on them.
