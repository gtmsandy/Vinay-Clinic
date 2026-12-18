# Database Schema & Data Architecture — Vinay

## 1. Core Principles
- **Engine:** PostgreSQL 18 (normalized relational design, ACID transactions, native RLS).
- **Identifiers:** UUIDv7 primary keys (`uuid`), plus non-sequential human-readable clinic codes (`patient_code`, `rx_number`, `invoice_number`).
- **Timestamps:** `TIMESTAMPTZ` stored exclusively in UTC; converted to `Asia/Kathmandu` in API/UI presentation.
- **Money:** Integer `BIGINT` in **paisa** (1 NPR = 100 paisa); `CHECK (amount_paisa >= 0)` where appropriate.
- **Migrations:** Managed strictly via Alembic (`vinay_migrator` role). Runtime (`vinay_app`) has no DDL or `BYPASSRLS` privileges.
- **Soft-Delete / Immutability:** Signed clinical records, signed prescriptions, financial ledger rows, and audit logs are never hard-deleted.

---

## 2. Conceptual Entity-Relationship Diagram

```mermaid
erDiagram
    CLINICS ||--o{ DOCTOR_PROFILES : "employs"
    CLINICS ||--o{ CLINIC_HOURS : "defines"
    CLINICS ||--o{ APPOINTMENTS : "hosts"
    CLINICS ||--o{ CLINIC_SETTINGS : "configures"
    CLINICS ||--o{ FEATURE_FLAGS : "toggles"

    USERS ||--o{ USER_ROLES : "has"
    ROLES ||--o{ USER_ROLES : "assigned_to"
    USERS ||--o| DOCTOR_PROFILES : "maps_to"
    USERS ||--o{ USER_PATIENT_LINKS : "authorized_for"
    PATIENTS ||--o{ USER_PATIENT_LINKS : "accessed_by"
    PATIENTS ||--o{ CONSENT_RECORDS : "grants"

    PATIENTS ||--o{ APPOINTMENTS : "books"
    DOCTOR_PROFILES ||--o{ DOCTOR_AVAILABILITY : "sets"
    DOCTOR_PROFILES ||--o{ SCHEDULE_EXCEPTIONS : "blocks"
    DOCTOR_PROFILES ||--o{ APPOINTMENTS : "attends"

    APPOINTMENTS ||--o{ APPOINTMENT_STATUS_HISTORY : "tracks"
    APPOINTMENTS ||--o| QUEUE_ENTRIES : "generates"
    QUEUE_ENTRIES ||--o{ QUEUE_EVENTS : "logs"
    QUEUE_ENTRIES ||--o{ URGENT_REQUESTS : "escalates"

    APPOINTMENTS ||--o| CONSULTATIONS : "initiates"
    PATIENTS ||--o{ CONSULTATIONS : "receives"
    DOCTOR_PROFILES ||--o{ CONSULTATIONS : "conducts"
    CONSULTATIONS ||--o{ CONSULTATION_VERSIONS : "snapshots"
    CONSULTATIONS ||--o{ CLINICAL_NOTES : "contains"
    CONSULTATIONS ||--o| AYURVEDIC_ASSESSMENTS : "records"
    CONSULTATIONS ||--o{ FOLLOW_UPS : "schedules"
    PATIENTS ||--o{ PATIENT_ALLERGIES : "declares"
    PATIENTS ||--o{ PATIENT_MEDICATIONS : "takes"
    PATIENTS ||--o{ MEDICAL_DOCUMENTS : "owns"

    CONSULTATIONS ||--o{ PRESCRIPTIONS : "produces"
    PRESCRIPTIONS ||--o{ PRESCRIPTION_VERSIONS : "versions"
    PRESCRIPTION_VERSIONS ||--o{ PRESCRIPTION_ITEMS : "lists"
    PRESCRIPTION_ITEMS ||--o{ MEDICINE_SCHEDULES : "generates"
    MEDICINE_SCHEDULES ||--o{ MEDICINE_ADHERENCE : "tracks"

    PATIENTS ||--o{ CONVERSATIONS : "participates"
    CONVERSATIONS ||--o{ MESSAGES : "contains"
    MESSAGES ||--o{ MESSAGE_ATTACHMENTS : "attaches"
    CONVERSATIONS ||--o{ CALL_SESSIONS : "initiates"

    MEDICINES ||--o{ MEDICINE_BATCHES : "stocked_in"
    SUPPLIERS ||--o{ PURCHASE_RECORDS : "supplies"
    MEDICINE_BATCHES ||--o{ STOCK_MOVEMENTS : "adjusts"
    PRESCRIPTIONS ||--o{ DISPENSING_RECORDS : "dispenses"
    DISPENSING_RECORDS ||--o{ DISPENSING_ITEMS : "draws_from"

    PATIENTS ||--o{ INVOICES : "billed_via"
    INVOICES ||--o{ INVOICE_ITEMS : "itemizes"
    INVOICES ||--o{ PAYMENTS : "paid_by"
    PAYMENTS ||--o{ REFUNDS : "refunded_by"

    THERAPY_SERVICES ||--o{ THERAPY_PACKAGES : "bundled_into"
    THERAPY_PACKAGES ||--o{ THERAPY_SESSIONS : "schedules"
    THERAPY_ROOMS ||--o{ THERAPY_SESSIONS : "hosts"
    THERAPIST_RESOURCES ||--o{ THERAPY_SESSIONS : "assigned_to"
```

---

## 3. Domain Table Summary & Key Constraints

### 3.1 Identity, Access & Clinic Scope
- `clinics`: `id`, `name`, `registration_number`, `address`, `timezone` (`Asia/Kathmandu`), `phone`, `is_active`.
- `users`: `id`, `external_auth_id` (unique), `email`, `phone_e164` (`+977...`), `full_name`, `preferred_language` (`en`|`ne`), `is_active`, `mfa_enabled`.
- `roles` (`PATIENT`, `DOCTOR`, `SUPER_ADMIN`) & `user_roles` (`user_id`, `role_id`, `clinic_id`, `granted_by`, `granted_at`).
- `patients`: `id`, `clinic_id`, `patient_code` (unique), `full_name`, `dob`, `age_years`, `gender`, `phone_e164` (non-unique! supports walk-ins & family sharing), `address`, `emergency_contact`, `is_walkin_unlinked`, `merged_into_patient_id`.
- `user_patient_links`: `id`, `user_id`, `patient_id`, `relationship_type` (`SELF`, `CHILD`, `PARENT`, `DEPENDENT`, `OTHER`), `access_level` (`FULL`, `BOOKING_ONLY`), `consent_record_id`, `is_active`, `revoked_at`. `UNIQUE (user_id, patient_id) WHERE is_active = true`.
- `consent_records`: `id`, `patient_id`, `granted_to_user_id`, `consent_type`, `status`, `evidence_ref`, `granted_at`, `revoked_at`.
- `doctor_profiles`: `id`, `user_id`, `clinic_id`, `display_name`, `nmc_or_ayurvedic_reg_no`, `qualifications`, `specialization`, `is_active`.
- `security_events` & `audit_logs`: Append-only tables (`actor_user_id`, `action`, `resource_type`, `resource_id`, `outcome`, `correlation_id`, `ip_hash`, `created_at`) — no raw clinical notes or secrets stored.

### 3.2 Scheduling & Live OPD Queue
- `clinic_hours` & `doctor_availability`: Weekly operating windows, slot duration minutes, max capacity per slot, break windows.
- `schedule_exceptions`: Holidays, doctor leave, temporary blocks (`start_at`, `end_at`, `reason`).
- `appointments`: `id`, `clinic_id`, `patient_id`, `doctor_profile_id`, `appointment_type` (`OPD`, `FOLLOW_UP`, `WALK_IN`, `PANCHAKARMA`, `REMOTE`), `status` (`BOOKED`, `CONFIRMED`, `CHECKED_IN`, `WAITING`, `IN_CONSULTATION`, `COMPLETED`, `CANCELLED`, `NO_SHOW`), `scheduled_start`, `scheduled_end`, `version`.
- `appointment_status_history`: Immutable transition audit trail.
- `queue_counters`: `(clinic_id, operating_date, service_type, last_token_number)` locked via `SELECT ... FOR UPDATE`.
- `queue_entries`: `id`, `clinic_id`, `appointment_id` (unique), `patient_id`, `operating_date`, `token_number`, `token_display`, `queue_status` (`WAITING`, `CALLED`, `IN_CONSULTATION`, `SKIPPED`, `COMPLETED`, `CANCELLED`), `priority_rank` (default `0`, escalated `>0` only by doctor/admin approval), `sort_order`. `UNIQUE (clinic_id, operating_date, token_number)`.
- `urgent_requests` & `queue_events`: Patient-submitted urgency requests (never auto-prioritized) + doctor approval record (`approved_by`, `reason`, `previous_position`, `new_position`, `approved_at`).

### 3.3 Clinical EMR, Ayurveda & Prescriptions
- `consultations`: `id`, `clinic_id`, `patient_id`, `doctor_profile_id`, `appointment_id`, `status` (`IN_PROGRESS`, `FINALIZED`, `AMENDED`), `chief_complaint`, `vitals_jsonb`, `patient_intake_jsonb`, `doctor_findings_jsonb`, `doctor_diagnosis`, `patient_visible_summary`, `is_summary_released`, `version` (optimistic locking for autosave), `finalized_at`.
- `clinical_notes`: Separate table for `note_visibility` (`PRIVATE_DOCTOR` vs. `PATIENT_VISIBLE`) so PostgreSQL RLS can completely block `PATIENT` rows where `note_visibility = 'PRIVATE_DOCTOR'`.
- `consultation_versions`: Immutable JSONB/structured snapshot created on finalization and every subsequent amendment.
- `ayurvedic_assessments`: `consultation_id`, `prakriti`, `vikriti`, `vata_notes`, `pitta_notes`, `kapha_notes`, `agni`, `nadi`, `mala`, `mutra`, `nidra`, `ahara_vihara`, `ayurvedic_diagnosis`, `assessment_jsonb` (all optional & doctor-confirmed).
- `patient_allergies` & `patient_medications`: Longitudinal active list with `source` (`PATIENT_REPORTED` vs. `DOCTOR_CONFIRMED`).
- `prescriptions` & `prescription_versions`: `status` (`DRAFT`, `SIGNED`, `AMENDED`, `VOIDED`), `version_number`, `signed_by`, `signed_at`, `diet_instructions_jsonb` (Pathya-Apathya snapshot), `pdf_document_id`. Signed versions are immutable (`TRIGGER` or DB policy blocks `UPDATE`/`DELETE` on `SIGNED` rows).
- `prescription_items`: `medicine_name`, `formulation`, `strength`, `dosage_value`, `dosage_unit`, `route`, `frequency`, `schedule_slots` (morning/afternoon/evening/bedtime), `food_timing`, `anupana`, `duration_days`, `quantity`, `instructions`.
- `medicine_schedules` & `medicine_adherence`: Generated strictly from `SIGNED` `prescription_items`; preserves doctor's non-clock timings if exact clock time wasn't specified.
- `clinical_templates` & `diet_templates`: Bilingual (`en`/`ne`) doctor-authored reusable templates.
- `follow_ups`: `consultation_id`, `patient_id`, `due_date`, `reason`, `instructions`, `priority`, `status`.
- `medical_documents`: `id`, `clinic_id`, `patient_id`, `consultation_id`, `uploaded_by_user_id`, `object_key` (random UUID key, never filename), `sha256`, `mime_type`, `size_bytes`, `scan_status` (`QUARANTINED`, `CLEAN`, `INFECTED`), `document_category`.

### 3.4 Communication & Notifications
- `conversations`, `conversation_participants`, `messages`, `message_attachments`, `call_sessions` (LiveKit room IDs, disabled until configured).
- `auth_sessions`, `mfa_enrollments`, `recovery_codes`, `notifications`, `notification_preferences`, `notification_delivery_attempts`, `background_jobs` (Phase 2+ `SELECT FOR UPDATE SKIP LOCKED` with `locked_until`, `retry_count`, `next_run_at`, `idempotency_key`), `webhook_events` (reserved for future provider integrations), `rate_limit_buckets` (prod shared coordination), `idempotency_keys`.

### 3.5 Optional Pharmacy Inventory, Billing & Panchakarma
- `medicines`, `suppliers`, `purchase_records`, `medicine_batches` (`expiry_date`, `qty_available >= 0` CHECK constraint), `stock_movements`, `dispensing_records`, `dispensing_items`.
- `invoices`, `invoice_items`, `payments`, `refunds` (all `BIGINT` paisa).
- `therapy_services`, `therapy_rooms`, `therapist_resources` (no `user_id` required), `therapy_packages`, `therapy_sessions` (with PostgreSQL `EXCLUDE USING gist` or transactional overlap checks on room & therapist time ranges).

### 3.6 Phase 1 Incremental Migration Scope
In **Phase 1**, Alembic creates only the tables required for foundation, native identity, clinic configuration, auditing, and future integration idempotency (`clinics`, `clinic_settings`, `feature_flags`, `users`, `roles`, `user_roles`, `patients`, `user_patient_links`, `doctor_profiles`, `consent_records`, `security_events`, `audit_logs`, `auth_sessions`, `mfa_enrollments`, `recovery_codes`, `webhook_events`). Future domain tables (`appointments`, `queue_entries`, `consultations`, `prescriptions`, `invoices`, `medicine_batches`, `therapy_sessions`, `background_jobs`) are added in their respective phases.
- `medicines`, `suppliers`, `purchase_records`, `medicine_batches` (`expiry_date`, `qty_available >= 0` CHECK constraint), `stock_movements`, `dispensing_records`, `dispensing_items`.
- `invoices`, `invoice_items`, `payments`, `refunds` (all `BIGINT` paisa).
- `therapy_services`, `therapy_rooms`, `therapist_resources` (no `user_id` required), `therapy_packages`, `therapy_sessions` (with PostgreSQL `EXCLUDE USING gist` or transactional overlap checks on room & therapist time ranges).

---

## 4. Row-Level Security (RLS) Policy Matrix

All tables containing patient-scoped data enable `ENABLE ROW LEVEL SECURITY` and `FORCE ROW LEVEL SECURITY`:

| Table Group | `PATIENT` Role (`vinay_app`) | `DOCTOR` Role (`vinay_app`) | `SUPER_ADMIN` Role (`vinay_app`) |
| :--- | :--- | :--- | :--- |
| `patients`, `appointments`, `queue_entries`, `medical_documents` | `SELECT/INSERT/UPDATE` only where `patient_id` is in active `user_patient_links` for `current_user_id` | Full clinic-scoped access for assigned/clinic patients | Administrative metadata only where authorized |
| `clinical_notes` | `SELECT` **ONLY** where `note_visibility = 'PATIENT_VISIBLE'` AND authorized `user_patient_link` | Full clinic-scoped clinical access | **DENIED** unless user also holds `DOCTOR` role |
| `consultations`, `ayurvedic_assessments` | `SELECT` released summary columns via API schema + RLS on patient link (no private note exposure) | Full clinic-scoped access | **DENIED** clinical content unless also `DOCTOR` |
| `prescriptions`, `prescription_items`, `medicine_schedules` | `SELECT` only `SIGNED`/`AMENDED` for linked patients; `INSERT` adherence only | Full clinic-scoped clinical authoring & signing | **DENIED** unless also `DOCTOR` |
| `invoices`, `payments`, `refunds` | `SELECT` own/linked patient invoices & receipts only | `SELECT` clinic billing if authorized | Full clinic billing management |
| `medicine_batches`, `stock_movements`, `clinic_settings`, `audit_logs` | **DENIED** | Read-only operational alerts where permitted | Full clinic admin management (append-only on `audit_logs`) |

---

## 5. Indexing, Migration & Retention Strategy

- **Indexing Strategy:**
  - Composite B-tree indexes on `(clinic_id, operating_date, queue_status, priority_rank DESC, sort_order ASC)` for sub-10ms live queue reads.
  - `(clinic_id, scheduled_start, scheduled_end)` for appointment overlap queries.
  - `(patient_id, created_at DESC)` on consultations, prescriptions, documents, and messages.
  - `(medicine_id, expiry_date ASC) WHERE qty_available > 0` for FEFO batch selection.
  - GIN/trigram index (`pg_trgm`) on `patients.full_name` and `patients.phone_e164` for instant doctor patient search.
- **Migration Strategy:** Forward-only Alembic scripts reviewed in PRs; CI runs `alembic upgrade head` + RLS verification tests on an ephemeral PostgreSQL 18 instance before any merge.
- **Retention & Archival Strategy:** Medical records, signed prescriptions, audit logs, and financial records are retained per applicable Nepalese healthcare and tax regulations (minimum 5–10 years archival policy; zero hard-deletes of finalized clinical artifacts; cold encrypted S3 archival for aged attachments).
# Phase 2 additions

Revisions `0005_phase2_scheduling_queue` through `0013_seed_public_metadata` add `clinic_hours`, `consultation_services`, `doctor_availability`, `schedule_exceptions`, `appointments`, `appointment_status_history`, `queue_counters`, `queue_entries`, `urgent_requests`, notifications, a separate token-only waiting-room projection, and owner-supplied public clinic metadata. All are clinic-scoped, have foreign keys and operational indexes, and use forced RLS; the runtime role has no permissive policy on private `queue_entries`.

Appointments own the booking lifecycle; queue entries own checked-in operational state. Token uniqueness is `(clinic_id, local_date, token_number)`, allocated under a row lock on `queue_counters`.
