# Product Requirements Document (PRD) — Vinay

**Document Status:** Phase 0 Draft (Pending Approval)  
**Target Region:** Nepal (`Asia/Kathmandu`, `NPR`, English & Nepali)  
**Product Name:** Vinay — Ayurvedic Clinic Management & Patient Care Platform  

---

## 1. Problem Statement & Clinic Context

An Ayurvedic clinic in Nepal currently serves ~20–30 patients/day and is relocating to a higher-volume area. Manual paper registers, ad-hoc phone calls/WhatsApp messages to the doctor's personal phone, and verbal medicine schedules do not scale safely when patient volume grows to **100–200 patients/day**.

Vinay replaces fragmented manual workflows with a calm, bilingual (English / Nepali), privacy-first web and Progressive Web App (PWA) platform that:
- Protects **patient safety** (explicit allergy/medication capture, immutable signed prescriptions, strict separation of patient-reported vs. doctor-observed findings, no automated clinical diagnosis/prescribing, explicit emergency disclaimers).
- Serves **elderly and low-tech-literacy patients** (large typography, 44x44px+ touch targets, 4-tab mobile navigation, family caregiver delegation, walk-in support without requiring a smartphone).
- Respects a **busy single primary doctor's time** (keyboard-driven Doctor Workspace, clinical/Ayurvedic/Pathya-Apathya templates, autosaved drafts, unified doctor + clinic-admin workspace, configurable chat/call availability windows).
- Scales cleanly from **1 primary doctor and 1 clinic location** today to additional doctors and locations later.

---

## 2. Capacity & Non-Functional Targets

| Metric | Initial Target | Notes |
| :--- | :--- | :--- |
| Daily patient throughput | 100–200 patients/day | Mix of online bookings, follow-ups, walk-ins |
| Concurrent patient sessions | >= 100 concurrent sessions | Initial k6/Autocannon load-testing baseline |
| Primary clinicians (Day 1) | 1 primary doctor (`DOCTOR` + `SUPER_ADMIN`) | Schema supports multi-doctor & multi-clinic expansion |
| Languages | English (`en`), Nepali (`ne`) | Unicode (`Inter` + `Noto Sans Devanagari`), professionally reviewed before prod |
| Timezone & Calendar | `Asia/Kathmandu` (UTC stored in DB) | Optional validated Bikram Sambat display (never primary DB representation) |
| Currency | `NPR` | Integer paisa (minor units) or `NUMERIC(12,2)`; never floating point |
| Platforms | Responsive Web + Installable PWA | Desktop, tablet, Android, iOS browsers (no separate native apps in v1) |

---

## 3. User Personas & Strict Role Model

Only **three** application roles are permitted:

1. **`PATIENT`**
   - **Self-managing adult:** Books appointments, views live token, uploads lab reports, views released summaries, follows medicine timetable, messages doctor during open hours.
   - **Caregiver / Family Manager:** Manages authorized dependents (elderly parents, children) under explicit consent/access grants while keeping separate medical records per patient.
   - **Walk-in Patient (Optional Smartphone):** Registered by doctor at clinic; linked later to a verified patient account via a secure verification workflow.
2. **`DOCTOR`**
   - Manages live OPD queue, conducts consultations, records clinical and Ayurvedic assessments, authors/signs/amends prescriptions, releases patient-visible summaries, approves urgent queue priority, manages templates and follow-ups, communicates within configured hours.
3. **`SUPER_ADMIN`**
   - Configures clinic hours, doctor availability, billing, pharmacy inventory, optional Panchakarma rooms/therapists (non-account resources), security settings, audit log review, and feature flags.
   - **Rule:** Administrative permissions do not grant unrestricted access to private clinical notes. The primary doctor holds both `DOCTOR` and `SUPER_ADMIN` through one unified Doctor Workspace.

Public entry provides only **Patient Login** and **Doctor Login** (no public doctor sign-up).

---

## 4. Feature Prioritization Roadmap

### P0 — Foundation & Core Clinical Safety (Phases 1–3)
- Authentication, MFA for Doctor/Super Admin, session security, and strict 3-role RBAC + PostgreSQL RLS.
- Bilingual UI (`en` / `ne`), Nepal phone normalization (`+977`), UTC/Kathmandu timezone handling.
- Public clinic portal (Home, About, Doctor info, Services, Hours, Location, Emergency Guidance, Privacy/Terms, Patient/Doctor Login).
- Patient registration (including doctor-created walk-in profiles, duplicate detection, secure walk-in account linking).
- Appointment booking engine (OPD, Follow-up, Walk-in; overlap & capacity enforcement; server-authoritative state machine; idempotency).
- Live OPD token & queue engine (transactional unique daily tokens, WebSocket updates + polling fallback, public privacy-preserving `/waiting-room` display).
- Urgent-attention request & doctor-approved priority escalation (with emergency disclaimer).
- Pre-visit intake (complaints, allergies, meds, private report uploads with magic-byte checks & quarantine, stored via private local dev storage / private S3 in production).
- Doctor Workspace (Today overview, queue, calendar, patient search, longitudinal EMR, structured Ayurvedic assessment, private notes vs. patient-visible summaries, draft autosave with optimistic version checks).
- Structured Prescription Editor (DRAFT/SIGNED/AMENDED/VOIDED immutable versions, Pathya-Apathya diet/lifestyle templates, server-rendered private A4 PDF).
- Follow-up scheduling & overdue tracking.

### P1 — Patient Care & Clinic Operations (Phases 4–5)
- Patient Portal 4-tab mobile UX (`Home`, `Visits`, `Records`, `Profile`) + prominent `Ask Doctor` CTA.
- Family profile management with explicit authorization grants, adult consent rules, and revocation.
- Medicine timetable derived strictly from signed prescriptions + patient dose-taken/missed tracking (no auto-dose adjustment) + privacy-safe generic reminders.
- PWA manifest, installability, network status banner, static-only service worker caching (never caching PHI).
- Billing & NPR ledger (consultation, medicine, therapy fees, discounts, partial payments, cash/manual payment recording, invoices, receipts, refunds, daily financial summary).
- Optional Pharmacy Inventory (catalog, suppliers, batches, expiry dates, FEFO dispensing on confirmation only, negative-stock prevention, expiry/low-stock alerts, returns).
- Operational analytics & immutable audit logging.

### P2 — Communication & Optional Services (Phase 6)
- Secure patient-doctor messaging with backend-enforced availability windows, breaks, holidays, attachments, and emergency disclaimer.
- Provider-independent notification engine (in-app first; PostgreSQL `SKIP LOCKED` background job worker retries/outbox; optional SMS/email/push adapters gated by configured credentials).
- Feature-flagged **Panchakarma** module (services, packages, rooms, therapist resources, conflict-free multi-day scheduling, "Session X of Y" progress, doctor-approved prep instructions).
- Optional Audio/Video Consultation via LiveKit/WebRTC adapter (short-lived room tokens, availability check, disabled until provider credentials are configured).

### P3 — Future Expansion (Post-Pilot, Architecturally Prepared)
- Online Nepal payment gateways (eSewa / Khalti) — adapters designed, disabled until merchant verification & webhook signature validation are completed.
- Multi-doctor & multi-clinic branch expansion (all core tables carry `clinic_id` / `doctor_profile_id` scoping).
- Validated Bikram Sambat dual-date display (enabled only after conversion test suite passes against official reference tables).

---

## 5. Clinical Safety & Non-Goals (Explicit Guardrails)

1. **No Automated Clinical Decisions:** Vinay never infers Prakriti, Vikriti, Dosha imbalance, clinical diagnoses, or prescriptions automatically from intake or templates.
2. **Not an Emergency Service:** Prominent emergency banners instruct life-threatening cases to seek immediate emergency hospital care rather than waiting for an OPD slot or chat reply.
3. **Private vs. Patient-Visible Separation:** Doctor private notes are excluded at API schema and database projection levels from patient responses unless explicitly summarized and released by the doctor.
4. **Immutable Signed Artifacts:** Signed consultations and prescriptions cannot be silently edited or hard-deleted; changes require traceable amendments.
5. **No Unverified Third-Party PHI Sharing:** Medical documents and notes are never sent to external AI APIs.

---

## 6. Acceptance Criteria Summary

- **Production readiness targets:** Native password/session auth + privileged MFA, verified RLS negative tests (`PATIENT` cannot read another patient or private notes), concurrency tests (zero duplicate tokens, zero double-booked slots, zero negative inventory), passing E2E journey, OWASP ASVS L2 security audit with no unresolved critical/high risks, k6 100-concurrent-session load report, accessibility verification (320px–1440px, Lighthouse/axe), and tested native PostgreSQL backup restoration.
