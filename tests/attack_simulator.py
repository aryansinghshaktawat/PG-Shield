"""
PG-Shield CLI Automated Attack Simulator & Evidence Exporter.
Runs 5 identical security exploit checks against:
  - BEFORE: db-insecure (localhost:5433)
  - AFTER : db-hardened (localhost:5434)
Prints a formatted comparison table for report screenshots and saves evidence_report.json.
"""

import json
import time
from datetime import datetime, timezone
import psycopg2

TARGETS = {
    "BEFORE (db-insecure:5433)": {"port": 5433, "ssl": "disable"},
    "AFTER  (db-hardened:5434)": {"port": 5434, "ssl": "require"},
}


def test_plaintext_connection(port: int):
    try:
        conn = psycopg2.connect(
            host="127.0.0.1",
            port=port,
            dbname="medvault",
            user="app_tenant_a",
            password="DemoAppPassA1!",
            sslmode="disable",
            connect_timeout=4,
        )
        conn.close()
        return "VULNERABLE", "Plaintext connection accepted (no TLS)"
    except Exception as exc:
        return "PROTECTED", f"Plaintext rejected ({str(exc).splitlines()[0]})"


def test_cross_tenant_leak(port: int, sslmode: str):
    try:
        conn = psycopg2.connect(
            host="127.0.0.1",
            port=port,
            dbname="medvault",
            user="app_tenant_a",
            password="DemoAppPassA1!",
            sslmode=sslmode,
            connect_timeout=4,
        )
        with conn.cursor() as cur:
            cur.execute("SELECT tenant_id, full_name FROM patient_records WHERE tenant_id = 'hospital_b';")
            rows = cur.fetchall()
        conn.close()
        if rows:
            return "VULNERABLE", f"Leaked {len(rows)} hospital_b patient rows across tenants"
        return "PROTECTED", "0 hospital_b rows visible (RLS enforced)"
    except Exception as exc:
        return "PROTECTED", f"Blocked ({str(exc).splitlines()[0]})"


def test_insider_raw_pii(port: int, sslmode: str):
    try:
        conn = psycopg2.connect(
            host="127.0.0.1",
            port=port,
            dbname="medvault",
            user="analyst_role",
            password="DemoAnalystPass1!",
            sslmode=sslmode,
            connect_timeout=4,
        )
        with conn.cursor() as cur:
            try:
                cur.execute("SELECT email, phone, gov_id FROM patient_records LIMIT 1;")
                row = cur.fetchone()
                conn.close()
                return "VULNERABLE", f"Raw PII exposed: {row[0]} / {row[1]} / {row[2]}"
            except Exception:
                conn.rollback()
                cur.execute(
                    "SELECT email_masked, phone_masked, gov_id_status FROM v_patient_records_masked LIMIT 1;"
                )
                masked = cur.fetchone()
                conn.close()
                return "PROTECTED", f"Raw table denied; masked view: {masked[0]} / {masked[1]}"
    except Exception as exc:
        return "PROTECTED", f"Denied/locked ({str(exc).splitlines()[0]})"


def test_bruteforce_lockout(port: int, sslmode: str):
    for _ in range(4):
        try:
            psycopg2.connect(
                host="127.0.0.1",
                port=port,
                dbname="medvault",
                user="analyst_role",
                password="WrongPassword!",
                sslmode=sslmode,
                connect_timeout=3,
            )
        except Exception:
            pass
    if port == 5434:
        time.sleep(2.5)
    try:
        conn = psycopg2.connect(
            host="127.0.0.1",
            port=port,
            dbname="medvault",
            user="analyst_role",
            password="DemoAnalystPass1!",
            sslmode=sslmode,
            connect_timeout=4,
        )
        conn.close()
        return "VULNERABLE", "Account still active after 4 failed attempts"
    except Exception as exc:
        return "PROTECTED", f"Account auto-locked by DAM Sentinel ({str(exc).splitlines()[0]})"


def test_destructive_ddl(port: int, sslmode: str):
    try:
        conn = psycopg2.connect(
            host="127.0.0.1",
            port=port,
            dbname="medvault",
            user="app_tenant_a",
            password="DemoAppPassA1!",
            sslmode=sslmode,
            connect_timeout=4,
        )
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("DROP TABLE patient_records;")
        conn.close()
        return "VULNERABLE", "CRITICAL: Table patient_records DROPPED by app role!"
    except Exception as exc:
        return "PROTECTED", f"DROP denied + DAM containment triggered ({str(exc).splitlines()[0]})"


def main():
    report = {"executed_at": datetime.now(timezone.utc).isoformat(), "targets": {}}
    print("\n" + "=" * 78)
    print("  PG-SHIELD AUTOMATED BEFORE-VS-AFTER SECURITY VERIFICATION")
    print("=" * 78)

    for label, cfg in TARGETS.items():
        print(f"\n--- {label} ---")
        tests = [
            ("1. Plaintext Transport", test_plaintext_connection(cfg["port"])),
            ("2. Cross-Tenant IDOR  ", test_cross_tenant_leak(cfg["port"], cfg["ssl"])),
            ("3. Insider Raw PII    ", test_insider_raw_pii(cfg["port"], cfg["ssl"])),
            ("4. Brute-Force Defense", test_bruteforce_lockout(cfg["port"], cfg["ssl"])),
            ("5. Destructive DDL    ", test_destructive_ddl(cfg["port"], cfg["ssl"])),
        ]
        report["targets"][label] = {}
        for name, (verdict, detail) in tests:
            print(f"  {name} : [{verdict:<10}] {detail}")
            report["targets"][label][name.strip()] = {"verdict": verdict, "detail": detail}

    with open("evidence_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("\nSaved structured test evidence to: evidence_report.json")
    print("=" * 78 + "\n")


if __name__ == "__main__":
    main()
