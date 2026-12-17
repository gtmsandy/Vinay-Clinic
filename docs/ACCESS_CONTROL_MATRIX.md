# Role & Access Control Matrix — Vinay

## 1. Permitted Application Roles

Exactly **three** application roles exist:
1. `PATIENT`
2. `DOCTOR`
3. `SUPER_ADMIN`

- No receptionist, pharmacist, or therapist login roles exist in v1 (therapists exist strictly as scheduling resources).
- The primary doctor may hold **both** `DOCTOR` and `SUPER_ADMIN` roles, exposed through one unified Doctor Workspace.
- Public entry offers only **Patient Login** and **Doctor Login**. Public doctor registration is disabled.
- All authorization checks execute on the **FastAPI backend** and are reinforced by **PostgreSQL Row-Level Security (RLS)**.

---

## 2. Capability Matrix

| Capability / Resource | Public (Unauthenticated) | `PATIENT` | `DOCTOR` | `SUPER_ADMIN` (without `DOCTOR`) |
| :--- | :---: | :---: | :---: | :---: |
| Clinic public pages, services, hours, emergency info | Read | Read | Read | Read |
| Public waiting-room token display (`/waiting-room`) | Tokens Only (No PII) | Tokens Only | Tokens Only | Tokens Only |
| Own & authorized family profile management | - | Read / Write (Consent-gated) | Read / Walk-in Create | Read (Limited Admin) |
| Duplicate patient merge & walk-in account linking | - | Request Link | Approve / Link | Approve / Link |
| Book / reschedule / cancel own or family appointments | - | Own / Linked | Any Clinic Patient | Clinic Schedule Admin |
| Check-in, call next, skip/recall, mark no-show | - | - | Full | View / Support |
| Submit urgent-attention request | - | Own / Linked | - | - |
| Approve / remove urgent queue priority | - | - | Full (Audited) | Full (Audited) |
| Pre-visit intake & private lab report upload | - | Own / Linked | Read | - |
| Longitudinal medical history & Ayurvedic assessment | - | Released Only | Full | **Denied** |
| Private doctor clinical notes | - | **Denied** | Full | **Denied** |
| Create / sign / amend / void prescriptions | - | Read Signed Only | Full | **Denied** |
| Medicine timetable & adherence logging | - | Own / Linked | Read | - |
| Secure messaging & availability-enforced calls | - | Linked Doctor (Open Hours) | Full + Availability Config | - |
| Pharmacy inventory & batch dispensing | - | - | Read Alerts / Dispense (if configured) | Full |
| Billing, invoices, payments, refunds | - | Own / Linked Receipts | View Summary (if permitted) | Full |
| Operational analytics & audit log viewer | - | - | Clinic Metrics (if permitted) | Full |
| Role management, clinic settings, feature flags | - | - | - | Full (Re-auth + MFA) |

---

## 3. Family Delegation & Consent Rules
- Sharing a phone number **never** automatically links patients or grants family access.
- Dependent profiles (children, elderly under documented caregiver consent) require explicit `user_patient_links` + `consent_records`.
- Competent adult patients require explicit authorization/verification before another account can view their clinical records.
- Patients or authorized doctors/admins can revoke family access immediately; revocation takes effect on the next API request.

## 4. Negative Authorization Guarantees (Mandatory Automated Tests)
- `PATIENT` A requesting `PATIENT` B's appointment, queue entry, consultation, prescription, invoice, or document -> `403 Forbidden` (and `0` rows returned under RLS).
- `PATIENT` requesting `PRIVATE_DOCTOR` clinical notes -> Excluded from schema and blocked by RLS.
- `PATIENT` attempting to alter `priority_rank`, prescription items, or roles -> `403 Forbidden`.
- `SUPER_ADMIN` (without `DOCTOR`) attempting to read `clinical_notes` or `ayurvedic_assessments` -> `403 Forbidden` / RLS denied.
- `PATIENT` sending a chat message outside doctor's configured availability window -> `403 Forbidden` / `409 Conflict` with clear availability window error code.
# Phase 2 access rules

Patients may read and book only appointments and queue entries connected through active `user_patient_links`; they may submit urgent requests for their own appointments but cannot approve priority or mutate queue state. Doctors may operate within their clinic, configure their own availability, create walk-ins, check patients in, control queue state, and approve urgent requests after MFA. SUPER_ADMIN retains configuration authority. New Phase 2 tables use forced RLS and `vinay_app` remains non-owner and `NOBYPASSRLS`.
