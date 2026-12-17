-- =============================================================================
-- VINAY — POSTGRESQL 18 INITIAL DATABASE & ROLE PROVISIONING TEMPLATE
-- =============================================================================
-- Run this script manually as a PostgreSQL superuser (e.g. `postgres`) via psql
-- AFTER replacing the placeholder passwords below.
-- Do NOT commit real passwords. Do NOT modify unrelated existing databases.
-- =============================================================================

-- 1. Create dedicated roles (replace placeholder passwords before running)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'vinay_migrator') THEN
        CREATE ROLE vinay_migrator WITH LOGIN PASSWORD 'REPLACE_WITH_STRONG_MIGRATOR_PASSWORD'
            NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'vinay_app') THEN
        CREATE ROLE vinay_app WITH LOGIN PASSWORD 'REPLACE_WITH_STRONG_APP_PASSWORD'
            NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS NOINHERIT;
    END IF;
END
$$;

-- 2. Create the dedicated application database owned by vinay_migrator
-- (Run these outside a transaction block in psql if needed)
-- CREATE DATABASE vinay_clinic_dev OWNER vinay_migrator ENCODING 'UTF8' TEMPLATE template0;
-- CREATE DATABASE vinay_clinic_test OWNER vinay_migrator ENCODING 'UTF8' TEMPLATE template0;

-- 3. Connect to vinay_clinic_dev (and repeat for vinay_clinic_test) and configure schema permissions:
-- \c vinay_clinic_dev
-- REVOKE ALL ON SCHEMA public FROM PUBLIC;
-- GRANT USAGE, CREATE ON SCHEMA public TO vinay_migrator;
-- GRANT USAGE ON SCHEMA public TO vinay_app;
-- ALTER DEFAULT PRIVILEGES FOR ROLE vinay_migrator IN SCHEMA public
--     GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO vinay_app;
-- ALTER DEFAULT PRIVILEGES FOR ROLE vinay_migrator IN SCHEMA public
--     GRANT USAGE, SELECT ON SEQUENCES TO vinay_app;
