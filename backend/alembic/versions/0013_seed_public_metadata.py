"""Permit migrator-owned public metadata maintenance and seed the supplied values."""

from collections.abc import Sequence

from alembic import op

revision: str = "0013_seed_public_metadata"
down_revision: str | Sequence[str] | None = "0012_official_clinic_metadata"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        CREATE POLICY clinic_settings_migrator_access ON clinic_settings FOR ALL
            USING (current_user = 'vinay_migrator')
            WITH CHECK (current_user = 'vinay_migrator');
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
        WHERE clinic_id=(SELECT id FROM clinics WHERE slug='vinay-main');
    """)


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS clinic_settings_migrator_access ON clinic_settings")
