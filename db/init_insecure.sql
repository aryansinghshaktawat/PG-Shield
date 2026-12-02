-- ==============================================================================
-- PG-Shield BASELINE (Deliberately Insecure Local Lab Target - Port 5433)
-- Synthetic dummy records ONLY. Never deploy this instance publicly.
-- ==============================================================================

CREATE TABLE IF NOT EXISTS patient_records (
    id SERIAL PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL,
    gov_id TEXT NOT NULL,
    diagnosis TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

INSERT INTO patient_records (tenant_id, full_name, email, phone, gov_id, diagnosis) VALUES
('hospital_a', 'Aarav Demo',   'aarav.demo@example.test',   '9876543210', 'DEMO-ID-1001', 'Hypertension'),
('hospital_a', 'Meera Demo',   'meera.demo@example.test',   '9876543211', 'DEMO-ID-1002', 'Asthma'),
('hospital_a', 'Kabir Demo',   'kabir.demo@example.test',   '9876543212', 'DEMO-ID-1003', 'Allergic Rhinitis'),
('hospital_b', 'Rohan Demo',   'rohan.demo@example.test',   '9876543220', 'DEMO-ID-2001', 'Type 2 Diabetes'),
('hospital_b', 'Priya Demo',   'priya.demo@example.test',   '9876543221', 'DEMO-ID-2002', 'Migraine'),
('hospital_b', 'Ananya Demo',  'ananya.demo@example.test',  '9876543222', 'DEMO-ID-2003', 'Vitamin D Deficiency');

-- Anti-pattern: over-privileged shared roles with full DDL/DML access and plaintext PII
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_tenant_a') THEN
        CREATE ROLE app_tenant_a LOGIN PASSWORD 'DemoAppPassA1!';
    END IF;
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'analyst_role') THEN
        CREATE ROLE analyst_role LOGIN PASSWORD 'DemoAnalystPass1!';
    END IF;
END
$$;

GRANT ALL PRIVILEGES ON SCHEMA public TO app_tenant_a, analyst_role;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO app_tenant_a, analyst_role;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO app_tenant_a, analyst_role;
ALTER TABLE patient_records OWNER TO app_tenant_a;
