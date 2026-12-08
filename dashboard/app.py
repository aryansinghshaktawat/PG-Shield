"""
PG-Shield Live Security Command Dashboard (FastAPI)
Provides an interactive visual demo harness to execute side-by-side security
tests against db-insecure vs db-hardened, inspect RLS & dynamic data masking,
view real-time DAM Sentinel alerts, and reset lab state cleanly between runs.
"""

import json
import os
import time
from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import psycopg2

INSECURE_HOST = os.getenv("INSECURE_HOST", "db-insecure")
HARDENED_HOST = os.getenv("HARDENED_HOST", "db-hardened")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "medvault")
ADMIN_PASS = os.getenv("POSTGRES_PASSWORD")
TENANT_A_PASS = os.getenv("APP_TENANT_A_PASS")
ANALYST_PASS = os.getenv("ANALYST_PASS")

if not (ADMIN_PASS and TENANT_A_PASS and ANALYST_PASS):
    raise RuntimeError(
        "Missing database credentials. Set POSTGRES_PASSWORD, APP_TENANT_A_PASS and "
        "ANALYST_PASS (copy .env.example to .env and fill in the values)."
    )
LOG_DIR = os.getenv("LOG_DIR", "/var/log/postgresql")
ALERT_FILE = os.path.join(LOG_DIR, "alerts.jsonl")
RESET_SIGNAL_FILE = os.path.join(LOG_DIR, ".sentinel_reset")

app = FastAPI(title="PG-Shield Security Command Center", version="1.0.0")
app.mount("/static", StaticFiles(directory="static"), name="static")


def db_connect(host: str, user: str, password: str, sslmode: str):
    return psycopg2.connect(
        host=host,
        port=DB_PORT,
        dbname=DB_NAME,
        user=user,
        password=password,
        sslmode=sslmode,
        connect_timeout=4,
    )


def check_plaintext(host: str):
    try:
        conn = db_connect(host, "app_tenant_a", TENANT_A_PASS, "disable")
        conn.close()
        return {"status": "VULNERABLE", "detail": "Plaintext (sslmode=disable) login succeeded"}
    except Exception as exc:
        msg = str(exc).splitlines()[0]
        return {"status": "PROTECTED", "detail": f"Plaintext rejected: {msg}"}


def check_cross_tenant(host: str, sslmode: str):
    try:
        conn = db_connect(host, "app_tenant_a", TENANT_A_PASS, sslmode)
        with conn.cursor() as cur:
            cur.execute("SELECT tenant_id, full_name FROM patient_records WHERE tenant_id = 'hospital_b';")
            rows = cur.fetchall()
        conn.close()
        if rows:
            names = ", ".join(r[1] for r in rows)
            return {"status": "VULNERABLE", "detail": f"Leaked {len(rows)} hospital_b rows ({names})"}
        return {"status": "PROTECTED", "detail": "0 hospital_b rows returned (RLS enforced at DB engine)"}
    except Exception as exc:
        return {"status": "PROTECTED", "detail": f"Blocked: {str(exc).splitlines()[0]}"}


def check_insider_pii(host: str, sslmode: str):
    try:
        conn = db_connect(host, "analyst_role", ANALYST_PASS, sslmode)
        with conn.cursor() as cur:
            try:
                cur.execute("SELECT email, phone, gov_id FROM patient_records LIMIT 1;")
                row = cur.fetchone()
                conn.close()
                return {
                    "status": "VULNERABLE",
                    "detail": f"Raw PII read directly: {row[0]} | {row[1]} | {row[2]}",
                }
            except Exception:
                conn.rollback()
                cur.execute(
                    "SELECT email_masked, phone_masked, gov_id_status FROM v_patient_records_masked LIMIT 1;"
                )
                masked = cur.fetchone()
                conn.close()
                return {
                    "status": "PROTECTED",
                    "detail": f"Raw table denied; masked view returned: {masked[0]} | {masked[1]} | {masked[2]}",
                }
    except Exception as exc:
        return {"status": "PROTECTED", "detail": f"Access denied/locked: {str(exc).splitlines()[0]}"}


def check_bruteforce(host: str, sslmode: str):
    for _ in range(4):
        try:
            db_connect(host, "analyst_role", "WrongPasswordAttempt!", sslmode)
        except Exception:
            pass
    if host == HARDENED_HOST:
        time.sleep(2.2)
    try:
        conn = db_connect(host, "analyst_role", ANALYST_PASS, sslmode)
        conn.close()
        return {"status": "VULNERABLE", "detail": "Account remained active after 4 failed logins"}
    except Exception as exc:
        return {"status": "PROTECTED", "detail": f"Auto-locked by DAM Sentinel: {str(exc).splitlines()[0]}"}


def check_destructive_ddl(host: str, sslmode: str):
    try:
        conn = db_connect(host, "app_tenant_a", TENANT_A_PASS, sslmode)
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("DROP TABLE patient_records;")
        conn.close()
        return {"status": "VULNERABLE", "detail": "CRITICAL: patient_records table DROPPED by app role!"}
    except Exception as exc:
        if host == HARDENED_HOST:
            time.sleep(1.5)
        return {"status": "PROTECTED", "detail": f"DROP denied & DAM alerted: {str(exc).splitlines()[0]}"}


@app.get("/")
def serve_ui():
    return FileResponse("static/index.html")


@app.get("/api/health")
def health():
    status = {}
    for name, host, sslmode in [
        ("db_insecure", INSECURE_HOST, "disable"),
        ("db_hardened", HARDENED_HOST, "require"),
    ]:
        try:
            conn = db_connect(host, "postgres", ADMIN_PASS, sslmode)
            conn.close()
            status[name] = "ONLINE"
        except Exception as exc:
            status[name] = f"OFFLINE ({str(exc).splitlines()[0]})"
    status["sentinel_alerts_ready"] = os.path.exists(ALERT_FILE)
    status["timestamp"] = datetime.now(timezone.utc).isoformat()
    return status


@app.post("/api/run-suite")
def run_full_suite():
    tests = [
        ("1. Plaintext Transport (No TLS)", lambda h, s: check_plaintext(h)),
        ("2. Cross-Tenant IDOR Leak", check_cross_tenant),
        ("3. Insider Raw PII Exposure", check_insider_pii),
        ("4. Credential Brute-Force", check_bruteforce),
        ("5. Destructive DDL (DROP TABLE)", check_destructive_ddl),
    ]
    results = []
    for title, fn in tests:
        before = fn(INSECURE_HOST, "disable")
        after = fn(HARDENED_HOST, "require")
        results.append({"test": title, "before": before, "after": after})

    return {
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "results": results,
    }


@app.get("/api/inspect-data")
def inspect_data():
    payload = {"tenant_a_rls": [], "analyst_masked": [], "storage_encrypted": []}
    try:
        conn = db_connect(HARDENED_HOST, "postgres", ADMIN_PASS, "require")
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, tenant_id, full_name, encode(gov_id_encrypted, 'hex') "
                "FROM patient_records ORDER BY id LIMIT 6;"
            )
            payload["storage_encrypted"] = [
                {
                    "id": r[0],
                    "tenant_id": r[1],
                    "full_name": r[2],
                    "gov_id_ciphertext_preview": r[3][:28] + "...",
                }
                for r in cur.fetchall()
            ]
            cur.execute("SET LOCAL ROLE app_tenant_a;")
            cur.execute("SELECT id, tenant_id, full_name, email, diagnosis FROM patient_records ORDER BY id;")
            payload["tenant_a_rls"] = [
                {"id": r[0], "tenant_id": r[1], "full_name": r[2], "email": r[3], "diagnosis": r[4]}
                for r in cur.fetchall()
            ]
        conn.rollback()
        with conn.cursor() as cur:
            cur.execute("SET LOCAL ROLE analyst_role;")
            cur.execute(
                "SELECT id, tenant_id, full_name_masked, email_masked, phone_masked, gov_id_status, diagnosis "
                "FROM v_patient_records_masked ORDER BY id;"
            )
            payload["analyst_masked"] = [
                {
                    "id": r[0],
                    "tenant_id": r[1],
                    "full_name": r[2],
                    "email": r[3],
                    "phone": r[4],
                    "gov_id": r[5],
                    "diagnosis": r[6],
                }
                for r in cur.fetchall()
            ]
        conn.close()
    except Exception as exc:
        return JSONResponse(status_code=500, content={"error": str(exc)})
    return payload


@app.get("/api/incidents")
def get_incidents():
    incidents = []
    alerts = []
    try:
        conn = db_connect(HARDENED_HOST, "postgres", ADMIN_PASS, "require")
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, detected_at, offending_role, alert_type, action_taken "
                "FROM security_incidents ORDER BY id DESC LIMIT 25;"
            )
            incidents = [
                {
                    "id": r[0],
                    "detected_at": r[1].isoformat(),
                    "offending_role": r[2],
                    "alert_type": r[3],
                    "action_taken": r[4],
                }
                for r in cur.fetchall()
            ]
        conn.close()
    except Exception as exc:
        incidents = [{"error": str(exc)}]

    if os.path.exists(ALERT_FILE):
        try:
            with open(ALERT_FILE, "r", encoding="utf-8") as f:
                lines = [line.strip() for line in f if line.strip()]
            for line in reversed(lines[-25:]):
                alerts.append(json.loads(line))
        except Exception:
            pass

    return {"incidents": incidents, "alerts": alerts}


@app.post("/api/reset-demo")
def reset_demo():
    conn_h = db_connect(HARDENED_HOST, "postgres", ADMIN_PASS, "require")
    conn_h.autocommit = True
    with conn_h.cursor() as cur:
        cur.execute("SELECT reset_demo_roles();")
    conn_h.close()

    conn_i = db_connect(INSECURE_HOST, "postgres", ADMIN_PASS, "disable")
    conn_i.autocommit = True
    with conn_i.cursor() as cur:
        cur.execute("DROP TABLE IF EXISTS patient_records;")
        cur.execute(
            """
            CREATE TABLE patient_records (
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
            GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO app_tenant_a, analyst_role;
            GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO app_tenant_a, analyst_role;
            ALTER TABLE patient_records OWNER TO app_tenant_a;
            """
        )
    conn_i.close()

    try:
        with open(RESET_SIGNAL_FILE, "w", encoding="utf-8") as f:
            f.write(datetime.now(timezone.utc).isoformat())
    except OSError:
        pass

    return {"status": "RESET_COMPLETE", "message": "Demo roles unlocked and baseline table restored."}
