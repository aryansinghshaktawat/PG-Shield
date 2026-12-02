-- ==============================================================================
-- PG-Shield HARDENED DATABASE (Zero-Trust Multi-Tenant Defense - Port 5434)
-- Controls: pgcrypto Field Encryption, RLS Tenant Isolation, Security-Barrier
-- Dynamic Data Masking, Least-Privilege RBAC, Immutable Incident Audit Log,
-- and Scoped Automated Account Containment.
-- ==============================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 1. Core multi-tenant table with encrypted government identifier
CREATE TABLE patient_records (
    id SERIAL PRIMARY KEY,
    tenant_id TEXT NOT NULL CHECK (tenant_id IN ('hospital_a', 'hospital_b')),
    full_name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL,
    gov_id_encrypted BYTEA NOT NULL,
    diagnosis TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Synthetic dummy dataset (strictly non-real data)
INSERT INTO patient_records (tenant_id, full_name, email, phone, gov_id_encrypted, diagnosis) VALUES
('hospital_a', 'Aarav Demo',  'aarav.demo@example.test',  '9876543210', pgp_sym_encrypt('DEMO-ID-1001', 'demo-lab-key-only'), 'Hypertension'),
('hospital_a', 'Meera Demo',  'meera.demo@example.test',  '9876543211', pgp_sym_encrypt('DEMO-ID-1002', 'demo-lab-key-only'), 'Asthma'),
('hospital_a', 'Kabir Demo',  'kabir.demo@example.test',  '9876543212', pgp_sym_encrypt('DEMO-ID-1003', 'demo-lab-key-only'), 'Allergic Rhinitis'),
('hospital_b', 'Rohan Demo',  'rohan.demo@example.test',  '9876543220', pgp_sym_encrypt('DEMO-ID-2001', 'demo-lab-key-only'), 'Type 2 Diabetes'),
('hospital_b', 'Priya Demo',  'priya.demo@example.test',  '9876543221', pgp_sym_encrypt('DEMO-ID-2002', 'demo-lab-key-only'), 'Migraine'),
('hospital_b', 'Ananya Demo', 'ananya.demo@example.test', '9876543222', pgp_sym_encrypt('DEMO-ID-2003', 'demo-lab-key-only'), 'Vitamin D Deficiency');

-- 2. Append-only security incident ledger
CREATE TABLE security_incidents (
    id SERIAL PRIMARY KEY,
    detected_at TIMESTAMPTZ DEFAULT NOW(),
    offending_role TEXT NOT NULL,
    alert_type TEXT NOT NULL,
    action_taken TEXT NOT NULL
);

CREATE OR REPLACE FUNCTION prevent_incident_tampering()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF current_user <> 'postgres' THEN
        RAISE EXCEPTION 'Audit tampering blocked: security_incidents is append-only';
    END IF;
    RETURN OLD;
END;
$$;

CREATE TRIGGER trg_immutable_incidents
BEFORE UPDATE OR DELETE ON security_incidents
FOR EACH ROW EXECUTE FUNCTION prevent_incident_tampering();

-- 3. Least-Privilege RBAC Roles (SCRAM-SHA-256 hashed via server config)
CREATE ROLE app_tenant_a LOGIN PASSWORD 'DemoAppPassA1!';
CREATE ROLE app_tenant_b LOGIN PASSWORD 'DemoAppPassB1!';
CREATE ROLE analyst_role LOGIN PASSWORD 'DemoAnalystPass1!';
CREATE ROLE sec_responder LOGIN PASSWORD 'DemoResponderPass1!';

-- Strip dangerous PUBLIC schema defaults
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO app_tenant_a, app_tenant_b, analyst_role, sec_responder;

-- Application service roles: SELECT + INSERT only (NO UPDATE, DELETE, TRUNCATE, DROP)
GRANT SELECT, INSERT ON patient_records TO app_tenant_a, app_tenant_b;
GRANT USAGE, SELECT ON SEQUENCE patient_records_id_seq TO app_tenant_a, app_tenant_b;

-- 4. Row-Level Security (RLS) bound directly to authenticated DB identity
ALTER TABLE patient_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE patient_records FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation_select ON patient_records
FOR SELECT
USING (
    current_user = 'postgres' OR
    (current_user = 'app_tenant_a' AND tenant_id = 'hospital_a') OR
    (current_user = 'app_tenant_b' AND tenant_id = 'hospital_b')
);

CREATE POLICY tenant_isolation_insert ON patient_records
FOR INSERT
WITH CHECK (
    current_user = 'postgres' OR
    (current_user = 'app_tenant_a' AND tenant_id = 'hospital_a') OR
    (current_user = 'app_tenant_b' AND tenant_id = 'hospital_b')
);

-- 5. Security-Barrier Dynamic Data Masking View for Analysts
-- security_barrier=true prevents leaky-function side-channel extraction
CREATE VIEW v_patient_records_masked WITH (security_barrier = true) AS
SELECT
    id,
    tenant_id,
    LEFT(full_name, 1) || '****' AS full_name_masked,
    LEFT(email, 2) || '***@' || SPLIT_PART(email, '@', 2) AS email_masked,
    'XXXXXX' || RIGHT(phone, 4) AS phone_masked,
    '***PGCRYPTO-ENCRYPTED***' AS gov_id_status,
    diagnosis
FROM patient_records;

REVOKE ALL ON patient_records FROM analyst_role;
GRANT SELECT ON v_patient_records_masked TO analyst_role;

-- 6. Scoped Automated Containment Function (Least-Privilege Incident Responder)
CREATE OR REPLACE FUNCTION lock_compromised_role(target_role TEXT, reason TEXT)
RETURNS TEXT
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public
AS $$
DECLARE
    role_exists BOOLEAN;
BEGIN
    IF target_role IS NULL OR target_role = '' OR target_role IN ('postgres', 'sec_responder') THEN
        RETURN 'SKIPPED_PROTECTED_ROLE';
    END IF;

    SELECT EXISTS(SELECT 1 FROM pg_roles WHERE rolname = target_role) INTO role_exists;
    IF NOT role_exists THEN
        RETURN 'SKIPPED_UNKNOWN_ROLE';
    END IF;

    EXECUTE format('ALTER ROLE %I NOLOGIN', target_role);

    PERFORM pg_terminate_backend(pid)
    FROM pg_stat_activity
    WHERE usename = target_role AND pid <> pg_backend_pid();

    INSERT INTO security_incidents (offending_role, alert_type, action_taken)
    VALUES (target_role, reason, 'ROLE_LOCKED_AND_SESSIONS_TERMINATED');

    RETURN 'LOCKED:' || target_role;
END;
$$;

REVOKE ALL ON FUNCTION lock_compromised_role(TEXT, TEXT) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION lock_compromised_role(TEXT, TEXT) TO sec_responder;
GRANT SELECT ON security_incidents TO sec_responder;

-- 7. Demo Reset Helper (postgres superuser only, for repeatable live presentations)
CREATE OR REPLACE FUNCTION reset_demo_roles()
RETURNS TEXT
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, public
AS $$
BEGIN
    ALTER ROLE app_tenant_a LOGIN;
    ALTER ROLE app_tenant_b LOGIN;
    ALTER ROLE analyst_role LOGIN;
    RETURN 'DEMO_ROLES_RESTORED';
END;
$$;

REVOKE ALL ON FUNCTION reset_demo_roles() FROM PUBLIC;
