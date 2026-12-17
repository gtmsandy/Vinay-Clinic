# Native Authentication and MFA Setup

This file keeps its historical filename so old links do not break. Clerk was explicitly superseded in Phase 1.2 and is not part of the application.

## Local secrets

Copy `.env.example` to `backend/.env`. Generate local values without printing them:

```powershell
python -c "import secrets; print('CSRF_SECRET='+secrets.token_urlsafe(32)); print('MFA_ENCRYPTION_KEY='+secrets.token_urlsafe(32))"
```

Store the generated values only in the ignored `backend/.env` file. Production must use a managed secret store, `SECURE_COOKIES=true`, and HTTPS.

## Patient authentication

`POST /api/v1/auth/patient/register` accepts a Nepalese phone number, a 12-character minimum password, and a name. Registration creates only the `PATIENT` role and does not verify the phone number or automatically link an existing clinic record. SMS verification and clinic-assisted identity linking remain deferred.

`POST /api/v1/auth/login` accepts the phone number and password. The API sets an opaque HttpOnly `vinay_session` cookie and a readable `vinay_csrf` cookie. The raw session token is never stored in PostgreSQL or localStorage.

## Doctor provisioning and MFA

There is no public doctor registration. After migrations are current, run:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m app.scripts.provision_doctor --username doctor --email doctor@example.test --full-name "Synthetic Doctor" --grant-super-admin
```

The command prompts for the password twice and stores only its Argon2id hash. A doctor signs in with username/email, password, and a TOTP code. The authenticated doctor can call `POST /api/v1/auth/mfa/enroll`, scan the returned `otpauth_uri` in an authenticator, then call `POST /api/v1/auth/mfa/verify`. The encrypted secret remains server-side; recovery codes are not implemented yet and privileged recovery is intentionally unavailable rather than bypassing MFA.

## Relevant settings

- `SESSION_TTL_HOURS`: opaque session lifetime.
- `SECURE_COOKIES`: `true` behind HTTPS.
- `CSRF_SECRET`: required with 32+ characters in staging/production.
- `MFA_ENCRYPTION_KEY`: required with 32+ characters in staging/production.
- `REQUIRE_PRIVILEGED_MFA=true`: mandatory for doctor and super-admin sessions.

No Clerk credentials, webhook, external SMS gateway, or external MFA service is required.
