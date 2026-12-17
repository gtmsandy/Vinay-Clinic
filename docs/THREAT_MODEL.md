# Security Threat Model (STRIDE & OWASP ASVS L2 Baseline) — Vinay

## 1. Security Baseline & Assets Protected
- **Verification Standard:** OWASP ASVS Level 2 baseline + healthcare PHI safeguards.
- **High-Value Assets:** Patient medical history, private doctor notes, Ayurvedic assessments, signed prescriptions, uploaded lab PDFs/images, NPR billing ledger, doctor credentials/MFA, audit logs.

---

## 2. STRIDE Threat Analysis & Mitigations

| Category | Specific Threat Scenario | Severity | Mitigations in Vinay |
| :--- | :--- | :---: | :--- |
| **Spoofing** | Attacker spoofs user ID/role in request body/headers or forges a session | Critical | Argon2id passwords, hashed opaque sessions, mandatory TOTP for `DOCTOR`/`SUPER_ADMIN`, never trust client-submitted user ID/role, and rate limits |
| **Tampering** | Modifying signed prescriptions, altering queue priority, negative stock, tampering invoice totals or audit logs | Critical | Immutable `SIGNED` prescription versions, server-authoritative queue ordering with doctor-only priority escalation, `CHECK (qty_available >= 0)` & integer paisa billing, append-only audit logs |
| **Repudiation** | Denying who signed a prescription, approved urgent priority, adjusted stock, or viewed patient records | High | Tamper-evident `audit_logs` capturing `actor_user_id`, `action`, `resource_id`, `outcome`, `correlation_id`, UTC timestamp (no PHI payloads in logs) |
| **Information Disclosure** | IDOR/BOLA reading another patient's EMR, private doctor notes leaking, public storage bucket/dir, waiting-room TV showing names, `localStorage` PHI | Critical | 7-step API auth check + PostgreSQL `FORCE ROW LEVEL SECURITY` (`vinay_app` role w/o `BYPASSRLS`), separate `clinical_notes` visibility, out-of-tree private dev storage / private S3 w/ short-lived presigned URLs, token-only `/waiting-room`, zero PHI in `localStorage` or Service Worker cache |
| **Denial of Service** | Slot hoarding, OTP/SMS bombing, giant file uploads, WebSocket connection flood | High | Bounded in-process rate limiter (dev) + PostgreSQL-backed shared rate limiting (prod) keyed by IP + account + resource so shared clinic Wi-Fi isn't falsely blocked, `Idempotency-Key`, request size/timeout caps, upload byte limits |
| **Elevation of Privilege** | `PATIENT` registering as `DOCTOR`, `SUPER_ADMIN` reading private clinical notes, CSRF on state-changing requests | Critical | No public doctor signup, explicit `user_roles` check + RLS, `HttpOnly; Secure; SameSite` cookies + CSRF token for cookie-authenticated endpoints, re-authentication for sensitive admin actions |

---

## 3. Medical File & Communication Security Controls
- **File Uploads:** Validate magic bytes (PDF, PNG, JPEG only), enforce max file size (e.g., 10 MB), generate random UUID storage keys (never user filenames), store out-of-tree in private dev storage or private S3 in prod in `QUARANTINED` status until malware scan passes, serve via authorized downloads (`Content-Disposition: attachment` / safe CSP sandbox), never fetch arbitrary remote URLs (SSRF prevention).
- **Authentication:** Passwords use Argon2id; opaque session tokens are hashed before persistence; CSRF uses a double-submit token; privileged access requires encrypted TOTP MFA. Future provider webhooks remain out of the authentication path.
- **WebSockets:** Authenticate token on handshake, verify patient/doctor ownership of conversation or queue channel, enforce doctor availability server-side before accepting messages or creating LiveKit call tokens.
- **Security Headers:** Strict `Content-Security-Policy`, `Strict-Transport-Security` (HTTPS prod), `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, `X-Frame-Options: DENY`.
# Phase 2 threats and controls

- Double booking/token races: PostgreSQL overlap checks, idempotency keys, locked counters, and integration tests.
- Cross-patient disclosure: relationship-scoped policies and bounded response DTOs.
- Self-prioritization: urgent requests are patient-submitted but only MFA-authenticated doctors can approve them.
- Queue privacy: patient queue responses contain only the patient's own token/status; broad display endpoints are not added in this slice.
- First-login MFA bootstrap: a privileged session remains MFA-unverified until TOTP verification marks that session through a security-definer function.
