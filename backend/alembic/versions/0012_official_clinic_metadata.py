"""Store owner-supplied public clinic metadata without creating a doctor account."""

from collections.abc import Sequence

from alembic import op

revision: str = "0012_official_clinic_metadata"
down_revision: str | Sequence[str] | None = "0011_public_queue_projection"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE clinic_settings
            ADD COLUMN IF NOT EXISTS public_display_name varchar(200),
            ADD COLUMN IF NOT EXISTS public_doctor_name varchar(200),
            ADD COLUMN IF NOT EXISTS public_doctor_qualification varchar(255),
            ADD COLUMN IF NOT EXISTS public_doctor_registration varchar(100),
            ADD COLUMN IF NOT EXISTS public_doctor_designation varchar(200),
            ADD COLUMN IF NOT EXISTS public_address text,
            ADD COLUMN IF NOT EXISTS public_address_is_provisional boolean NOT NULL DEFAULT true,
            ADD COLUMN IF NOT EXISTS dda_number varchar(32),
            ADD COLUMN IF NOT EXISTS pan_number varchar(32),
            ADD COLUMN IF NOT EXISTS public_phone_display varchar(32);
        UPDATE clinics
        SET name='Vinay Ayurved Pharmacy and Clinic',
            timezone='Asia/Kathmandu', currency='NPR'
        WHERE slug='vinay-main';
        UPDATE clinic_settings cs
        SET public_display_name='Vinay Ayurved Pharmacy and Clinic',
            public_doctor_name='Dr. Vinay Kumar Harizan',
            public_doctor_qualification='BAMS (MPMSU), India',
            public_doctor_registration='NAMC 1137',
            public_doctor_designation='General Ayurved Physician',
            public_address='कपिलवस्तु नगरपालिका–१, पुरानो हाट बजार, तौलिहवा, कपिलवस्तु, उमा पेट्रोल पम्पको अगाडि।',
            public_address_is_provisional=true,
            dda_number='3820920185218', pan_number='624016795',
            public_phone_display='+977 9707••••23',
            operating_hours_summary='{"timezone":"Asia/Kathmandu","morning":"09:00–12:00","evening":"16:00–21:00","gap":"12:00–16:00","status":"schedule_configurable"}'::jsonb
        FROM clinics c WHERE cs.clinic_id=c.id AND c.slug='vinay-main';
    """)


def downgrade() -> None:
    op.execute("""
        ALTER TABLE clinic_settings
            DROP COLUMN IF EXISTS public_display_name,
            DROP COLUMN IF EXISTS public_doctor_name,
            DROP COLUMN IF EXISTS public_doctor_qualification,
            DROP COLUMN IF EXISTS public_doctor_registration,
            DROP COLUMN IF EXISTS public_doctor_designation,
            DROP COLUMN IF EXISTS public_address,
            DROP COLUMN IF EXISTS public_address_is_provisional,
            DROP COLUMN IF EXISTS dda_number,
            DROP COLUMN IF EXISTS pan_number,
            DROP COLUMN IF EXISTS public_phone_display;
    """)
