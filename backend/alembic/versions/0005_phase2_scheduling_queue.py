"""Add Phase 2 scheduling, appointment, queue, urgent-request, and notification tables."""

# SQL is intentionally kept readable in migration bodies.
# ruff: noqa: E501

from collections.abc import Sequence

from alembic import op

revision: str = "0005_phase2_scheduling_queue"
down_revision: str | Sequence[str] | None = "0004_runtime_readiness_privilege"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE clinic_hours (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            clinic_id uuid NOT NULL REFERENCES clinics(id) ON DELETE CASCADE,
            day_of_week smallint NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),
            window_start time NOT NULL,
            window_end time NOT NULL,
            effective_from date,
            effective_until date,
            is_active boolean NOT NULL DEFAULT true,
            created_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW()),
            updated_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW()),
            CHECK (window_start < window_end)
        );
        CREATE INDEX ix_clinic_hours_lookup ON clinic_hours(clinic_id, day_of_week, is_active);

        CREATE TABLE consultation_services (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            clinic_id uuid NOT NULL REFERENCES clinics(id) ON DELETE CASCADE,
            service_key varchar(64) NOT NULL,
            name_en varchar(160) NOT NULL,
            name_ne varchar(160) NOT NULL,
            description varchar(500),
            duration_minutes integer NOT NULL DEFAULT 30 CHECK (duration_minutes BETWEEN 5 AND 240),
            fee_metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
            is_active boolean NOT NULL DEFAULT true,
            created_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW()),
            updated_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW()),
            UNIQUE (clinic_id, service_key)
        );

        CREATE TABLE doctor_availability (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            clinic_id uuid NOT NULL REFERENCES clinics(id) ON DELETE CASCADE,
            doctor_user_id uuid NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
            day_of_week smallint NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),
            window_start time NOT NULL,
            window_end time NOT NULL,
            slot_duration_minutes integer NOT NULL DEFAULT 30 CHECK (slot_duration_minutes BETWEEN 5 AND 240),
            effective_from date,
            effective_until date,
            is_active boolean NOT NULL DEFAULT true,
            created_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW()),
            updated_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW()),
            CHECK (window_start < window_end)
        );
        CREATE INDEX ix_doctor_availability_lookup ON doctor_availability(clinic_id, doctor_user_id, day_of_week, is_active);

        CREATE TABLE schedule_exceptions (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            clinic_id uuid NOT NULL REFERENCES clinics(id) ON DELETE CASCADE,
            doctor_user_id uuid REFERENCES users(id) ON DELETE RESTRICT,
            local_date date NOT NULL,
            window_start time,
            window_end time,
            exception_type varchar(24) NOT NULL CHECK (exception_type IN ('HOLIDAY', 'LEAVE', 'BLOCKED', 'EXTENDED')),
            reason varchar(255),
            created_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW()),
            updated_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW()),
            CHECK ((window_start IS NULL AND window_end IS NULL) OR window_start < window_end)
        );
        CREATE INDEX ix_schedule_exceptions_lookup ON schedule_exceptions(clinic_id, local_date, doctor_user_id);

        CREATE TABLE appointments (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            clinic_id uuid NOT NULL REFERENCES clinics(id) ON DELETE RESTRICT,
            patient_id uuid NOT NULL REFERENCES patients(id) ON DELETE RESTRICT,
            booked_by_user_id uuid REFERENCES users(id) ON DELETE SET NULL,
            doctor_user_id uuid NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
            service_id uuid NOT NULL REFERENCES consultation_services(id) ON DELETE RESTRICT,
            local_date date NOT NULL,
            starts_at timestamptz NOT NULL,
            ends_at timestamptz NOT NULL,
            status varchar(24) NOT NULL DEFAULT 'BOOKED' CHECK (status IN ('BOOKED','CONFIRMED','CHECKED_IN','WAITING','IN_CONSULTATION','COMPLETED','CANCELLED','NO_SHOW')),
            booking_channel varchar(16) NOT NULL DEFAULT 'ONLINE' CHECK (booking_channel IN ('ONLINE','WALK_IN','DOCTOR')),
            visit_reason varchar(500),
            cancellation_reason varchar(255),
            cancelled_at timestamptz,
            cancelled_by_user_id uuid REFERENCES users(id) ON DELETE SET NULL,
            idempotency_key varchar(128),
            version integer NOT NULL DEFAULT 1,
            created_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW()),
            updated_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW()),
            CHECK (starts_at < ends_at),
            UNIQUE (clinic_id, idempotency_key)
        );
        CREATE INDEX ix_appointments_clinic_date ON appointments(clinic_id, local_date, starts_at);
        CREATE INDEX ix_appointments_patient_history ON appointments(patient_id, starts_at DESC);
        CREATE INDEX ix_appointments_queue_status ON appointments(clinic_id, local_date, status);

        CREATE TABLE appointment_status_history (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            appointment_id uuid NOT NULL REFERENCES appointments(id) ON DELETE CASCADE,
            from_status varchar(24),
            to_status varchar(24) NOT NULL,
            actor_user_id uuid REFERENCES users(id) ON DELETE SET NULL,
            reason varchar(255),
            created_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW())
        );
        CREATE INDEX ix_appointment_history_appointment ON appointment_status_history(appointment_id, created_at);

        CREATE TABLE queue_counters (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            clinic_id uuid NOT NULL REFERENCES clinics(id) ON DELETE CASCADE,
            local_date date NOT NULL,
            prefix varchar(8) NOT NULL DEFAULT 'A',
            next_number integer NOT NULL DEFAULT 1 CHECK (next_number > 0),
            UNIQUE (clinic_id, local_date)
        );

        CREATE TABLE queue_entries (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            clinic_id uuid NOT NULL REFERENCES clinics(id) ON DELETE RESTRICT,
            appointment_id uuid NOT NULL UNIQUE REFERENCES appointments(id) ON DELETE RESTRICT,
            patient_id uuid NOT NULL REFERENCES patients(id) ON DELETE RESTRICT,
            local_date date NOT NULL,
            token_number integer NOT NULL,
            token_label varchar(16) NOT NULL,
            state varchar(24) NOT NULL DEFAULT 'WAITING' CHECK (state IN ('WAITING','CALLED','IN_CONSULTATION','COMPLETED','SKIPPED','NO_SHOW','CANCELLED')),
            priority integer NOT NULL DEFAULT 0 CHECK (priority BETWEEN 0 AND 100),
            checked_in_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW()),
            called_at timestamptz,
            consultation_started_at timestamptz,
            consultation_completed_at timestamptz,
            version integer NOT NULL DEFAULT 1,
            created_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW()),
            updated_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW()),
            UNIQUE (clinic_id, local_date, token_number)
        );
        CREATE INDEX ix_queue_active_order ON queue_entries(clinic_id, local_date, state, priority DESC, checked_in_at, token_number);

        CREATE TABLE urgent_requests (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            clinic_id uuid NOT NULL REFERENCES clinics(id) ON DELETE RESTRICT,
            appointment_id uuid NOT NULL UNIQUE REFERENCES appointments(id) ON DELETE CASCADE,
            patient_id uuid NOT NULL REFERENCES patients(id) ON DELETE RESTRICT,
            requested_by_user_id uuid NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
            reviewed_by_user_id uuid REFERENCES users(id) ON DELETE SET NULL,
            status varchar(16) NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING','APPROVED','REJECTED','WITHDRAWN')),
            request_reason varchar(500) NOT NULL,
            decision_reason varchar(500),
            requested_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW()),
            decided_at timestamptz,
            created_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW()),
            updated_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW())
        );
        CREATE INDEX ix_urgent_requests_active ON urgent_requests(clinic_id, status, requested_at);

        CREATE TABLE notifications (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            clinic_id uuid NOT NULL REFERENCES clinics(id) ON DELETE CASCADE,
            recipient_user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            event_type varchar(48) NOT NULL,
            resource_type varchar(48),
            resource_id uuid,
            payload jsonb NOT NULL DEFAULT '{}'::jsonb,
            read_at timestamptz,
            created_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW())
        );
        CREATE INDEX ix_notifications_unread ON notifications(recipient_user_id, read_at, created_at DESC);

        INSERT INTO consultation_services (clinic_id, service_key, name_en, name_ne, description)
        SELECT id, 'new_opd', 'New OPD consultation', 'नयाँ ओपीडी परामर्श', 'Initial outpatient consultation'
        FROM clinics WHERE slug = 'vinay-main'
        ON CONFLICT (clinic_id, service_key) DO NOTHING;

        GRANT SELECT, INSERT, UPDATE ON clinic_hours, consultation_services, doctor_availability, schedule_exceptions,
            appointments, appointment_status_history, queue_counters, queue_entries, urgent_requests, notifications TO vinay_app;
        """
    )
    for table in (
        "clinic_hours",
        "consultation_services",
        "doctor_availability",
        "schedule_exceptions",
        "appointments",
        "appointment_status_history",
        "queue_counters",
        "queue_entries",
        "urgent_requests",
        "notifications",
    ):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")

    op.execute(
        """
        CREATE POLICY phase2_clinic_hours ON clinic_hours FOR ALL
            USING (clinic_id = public.app_current_clinic_id() AND (public.app_has_role('DOCTOR') OR public.app_has_role('SUPER_ADMIN')))
            WITH CHECK (clinic_id = public.app_current_clinic_id() AND (public.app_has_role('DOCTOR') OR public.app_has_role('SUPER_ADMIN')));
        CREATE POLICY phase2_services ON consultation_services FOR SELECT USING (clinic_id = public.app_current_clinic_id() AND is_active = true);
        CREATE POLICY phase2_services_admin ON consultation_services FOR ALL
            USING (clinic_id = public.app_current_clinic_id() AND public.app_has_role('SUPER_ADMIN'))
            WITH CHECK (clinic_id = public.app_current_clinic_id() AND public.app_has_role('SUPER_ADMIN'));
        CREATE POLICY phase2_availability ON doctor_availability FOR ALL
            USING (clinic_id = public.app_current_clinic_id() AND (public.app_has_role('DOCTOR') OR public.app_has_role('SUPER_ADMIN')))
            WITH CHECK (clinic_id = public.app_current_clinic_id() AND (public.app_has_role('DOCTOR') OR public.app_has_role('SUPER_ADMIN')));
        CREATE POLICY phase2_exceptions ON schedule_exceptions FOR ALL
            USING (clinic_id = public.app_current_clinic_id() AND (public.app_has_role('DOCTOR') OR public.app_has_role('SUPER_ADMIN')))
            WITH CHECK (clinic_id = public.app_current_clinic_id() AND (public.app_has_role('DOCTOR') OR public.app_has_role('SUPER_ADMIN')));
        CREATE POLICY phase2_appointments ON appointments FOR SELECT
            USING (clinic_id = public.app_current_clinic_id() AND (public.app_has_role('DOCTOR') OR EXISTS (SELECT 1 FROM user_patient_links l WHERE l.patient_id = appointments.patient_id AND l.user_id = public.app_current_user_id() AND l.is_active)));
        CREATE POLICY phase2_appointments_insert ON appointments FOR INSERT
            WITH CHECK (clinic_id = public.app_current_clinic_id() AND (public.app_has_role('DOCTOR') OR EXISTS (SELECT 1 FROM user_patient_links l WHERE l.patient_id = appointments.patient_id AND l.user_id = public.app_current_user_id() AND l.is_active AND l.access_level IN ('FULL','BOOKING_ONLY'))));
        CREATE POLICY phase2_appointments_update ON appointments FOR UPDATE
            USING (clinic_id = public.app_current_clinic_id() AND (public.app_has_role('DOCTOR') OR EXISTS (SELECT 1 FROM user_patient_links l WHERE l.patient_id = appointments.patient_id AND l.user_id = public.app_current_user_id() AND l.is_active)))
            WITH CHECK (clinic_id = public.app_current_clinic_id());
        CREATE POLICY phase2_history ON appointment_status_history FOR SELECT
            USING (EXISTS (SELECT 1 FROM appointments a WHERE a.id = appointment_id AND a.clinic_id = public.app_current_clinic_id() AND (public.app_has_role('DOCTOR') OR EXISTS (SELECT 1 FROM user_patient_links l WHERE l.patient_id = a.patient_id AND l.user_id = public.app_current_user_id() AND l.is_active))));
        CREATE POLICY phase2_history_insert ON appointment_status_history FOR INSERT WITH CHECK (EXISTS (SELECT 1 FROM appointments a WHERE a.id = appointment_id AND a.clinic_id = public.app_current_clinic_id()));
        CREATE POLICY phase2_counters ON queue_counters FOR ALL USING (clinic_id = public.app_current_clinic_id() AND public.app_has_role('DOCTOR')) WITH CHECK (clinic_id = public.app_current_clinic_id() AND public.app_has_role('DOCTOR'));
        CREATE POLICY phase2_queue ON queue_entries FOR SELECT
            USING (clinic_id = public.app_current_clinic_id() AND (public.app_has_role('DOCTOR') OR patient_id IN (SELECT l.patient_id FROM user_patient_links l WHERE l.user_id = public.app_current_user_id() AND l.is_active)));
        CREATE POLICY phase2_queue_write ON queue_entries FOR ALL
            USING (clinic_id = public.app_current_clinic_id() AND public.app_has_role('DOCTOR'))
            WITH CHECK (clinic_id = public.app_current_clinic_id() AND public.app_has_role('DOCTOR'));
        CREATE POLICY phase2_urgent ON urgent_requests FOR SELECT
            USING (clinic_id = public.app_current_clinic_id() AND (public.app_has_role('DOCTOR') OR requested_by_user_id = public.app_current_user_id()));
        CREATE POLICY phase2_urgent_insert ON urgent_requests FOR INSERT
            WITH CHECK (clinic_id = public.app_current_clinic_id() AND requested_by_user_id = public.app_current_user_id());
        CREATE POLICY phase2_urgent_update ON urgent_requests FOR UPDATE
            USING (clinic_id = public.app_current_clinic_id() AND (public.app_has_role('DOCTOR') OR requested_by_user_id = public.app_current_user_id()))
            WITH CHECK (clinic_id = public.app_current_clinic_id());
        CREATE POLICY phase2_notifications ON notifications FOR SELECT USING (clinic_id = public.app_current_clinic_id() AND recipient_user_id = public.app_current_user_id());
        CREATE POLICY phase2_notifications_update ON notifications FOR UPDATE USING (recipient_user_id = public.app_current_user_id()) WITH CHECK (recipient_user_id = public.app_current_user_id());
        CREATE POLICY phase2_notifications_insert ON notifications FOR INSERT WITH CHECK (clinic_id = public.app_current_clinic_id());
        """
    )


def downgrade() -> None:
    for table in (
        "notifications",
        "urgent_requests",
        "queue_entries",
        "queue_counters",
        "appointment_status_history",
        "appointments",
        "schedule_exceptions",
        "doctor_availability",
        "consultation_services",
        "clinic_hours",
    ):
        op.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
