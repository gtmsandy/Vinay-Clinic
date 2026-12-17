# API Plan (`/api/v1` & `/ws`) — Vinay

## 1. Cross-Cutting API Standards
- **Base Path:** `/api/v1`
- **Transport:** JSON over HTTPS (WSS for WebSockets).
- **Headers:** `X-Correlation-ID` (propagated to logs & responses), `Idempotency-Key` (required for booking creation, check-in, dispensing, payment recording).
- **Pagination & Filtering:** Cursor or `page`/`page_size` (capped at `100`) with `total`, `items`, `sort_by`, `sort_order`.
- **Error Envelope:**
  ```json
  {
    "error": {
      "code": "APPOINTMENT_SLOT_UNAVAILABLE",
      "message": "Selected slot is no longer available.",
      "correlation_id": "0194..."
    }
  }
  ```
- **Schema Hygiene:** Distinct `*Create`, `*Update`, `*Response` Pydantic v2 models; ORM objects are never returned directly. Interactive `/docs` and `/redoc` disabled when `ENVIRONMENT=production`.

---

## 2. Domain Route Groups

| Route Prefix | Key Endpoints |
| :--- | :--- |
| `/api/v1/health` | `GET /live`, `GET /ready` (DB & private storage readiness checks without exposing internals) |
| `/api/v1/public` | `GET /clinic`, `GET /doctor`, `GET /services`, `GET /hours`, `GET /availability-summary`, `GET /waiting-room/tokens` |
| `/api/v1/auth` | `GET /me`, `POST /session/verify`, `POST /logout`, `POST /reauthenticate` |
| `/api/v1/patients` | `GET /`, `POST /` (including doctor walk-in creation), `GET /{id}`, `PATCH /{id}`, `GET /duplicates`, `POST /{id}/link-account` |
| `/api/v1/family` | `GET /links`, `POST /links`, `DELETE /links/{id}`, `POST /consents` |
| `/api/v1/appointments` | `GET /`, `POST /` (Idempotent), `GET /{id}`, `PATCH /{id}/reschedule`, `POST /{id}/cancel`, `POST /{id}/check-in`, `POST /{id}/no-show` |
| `/api/v1/queue` | `GET /live`, `POST /call-next`, `POST /{entry_id}/start`, `POST /{entry_id}/complete`, `POST /{entry_id}/skip`, `POST /{entry_id}/recall`, `POST /urgent-requests`, `POST /urgent-requests/{id}/approve`, `POST /urgent-requests/{id}/remove` |
| `/api/v1/consultations` | `GET /`, `POST /`, `GET /{id}`, `PATCH /{id}/draft` (optimistic `version`), `POST /{id}/finalize`, `POST /{id}/amend`, `POST /{id}/release-summary`, `PUT /{id}/ayurvedic-assessment` |
| `/api/v1/prescriptions` | `GET /`, `POST /`, `PATCH /{id}`, `POST /{id}/sign`, `POST /{id}/amend`, `POST /{id}/void`, `GET /{id}/pdf` |
| `/api/v1/medicines` | `GET /timetable`, `POST /adherence`, `GET /catalog/presets` |
| `/api/v1/follow-ups` | `GET /`, `POST /`, `PATCH /{id}` |
| `/api/v1/documents` | `POST /upload-intent`, `POST /{id}/confirm`, `GET /{id}/download-url`, `DELETE /{id}` (soft-archive non-signed only) |
| `/api/v1/messages` | `GET /conversations`, `GET /conversations/{id}/messages`, `POST /conversations/{id}/messages` (availability enforced), `POST /conversations/{id}/read` |
| `/api/v1/calls` | `POST /sessions` (LiveKit short-lived token, feature-flagged), `POST /sessions/{id}/end` |
| `/api/v1/notifications` | `GET /`, `POST /{id}/read`, `GET /preferences`, `PUT /preferences` |
| `/api/v1/inventory` | `GET /medicines`, `POST /medicines`, `POST /purchases`, `GET /batches`, `POST /dispense`, `POST /adjustments`, `POST /returns`, `GET /alerts` |
| `/api/v1/billing` | `GET /invoices`, `POST /invoices`, `GET /invoices/{id}`, `POST /invoices/{id}/payments`, `POST /payments/{id}/refunds`, `GET /summary/daily` |
| `/api/v1/therapy` | Feature-flagged Panchakarma: `GET /services`, `GET /rooms`, `GET /therapists`, `POST /packages`, `POST /sessions`, `PATCH /sessions/{id}` |
| `/api/v1/analytics` | `GET /doctor-overview`, `GET /operations` (role-scoped) |
| `/api/v1/settings` | `GET /`, `PUT /clinic-hours`, `PUT /availability`, `POST /exceptions`, `PUT /communication-windows`, `PUT /feature-flags` |
| `/api/v1/audit` | `GET /events` (`SUPER_ADMIN` only, filtered & paginated) |

## 3. WebSocket Channels
- `WS /ws/queue`: Authenticated patient & doctor live queue updates (and scoped waiting-room non-PII stream).
- `WS /ws/messages`: Authenticated real-time message delivery/read receipts.
- `WS /ws/notifications`: Authenticated in-app notification badges.
# Phase 2 API surface

The Phase 2 endpoints are under `/api/v1` and require native cookie-session authentication. Patient operations are relationship-scoped; doctor operations require the `DOCTOR` role and privileged actions require completed MFA.

- `GET /services`, `POST /services`
- `GET /doctors`
- `POST /clinic/hours`, `POST /doctor/availability`, `POST /doctor/schedule-exceptions`
- `GET /availability/slots`
- `GET /patients/search`, `POST /patients/walk-in`
- `POST /appointments`, `GET /appointments`, `POST /appointments/{id}/cancel`, `POST /appointments/{id}/reschedule`, `POST /appointments/{id}/check-in`
- `GET /queue/today`, `POST /queue/{id}/call|start|complete|skip|recall`
- `POST /urgent-requests`, `POST /urgent-requests/{id}/approve|reject`
- `GET /notifications`, `POST /notifications/{id}/read`
- `GET /public/waiting-room` returns only clinic name, token labels, queue states, and update time; it never returns patient or appointment identifiers.

Appointment times are timezone-aware and validated against doctor availability and schedule exceptions. Queue tokens use a locked PostgreSQL counter scoped by clinic and Kathmandu local date.
