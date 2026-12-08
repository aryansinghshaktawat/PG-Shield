"""
PG-Shield Database Activity Monitoring (DAM) & Automated Containment Sentinel.
Continuously tails PostgreSQL CSV audit logs, detects brute-force attacks,
unauthorized RBAC access attempts, and destructive DDL commands, logs structured
JSONL security alerts, and triggers least-privilege role containment over TLS.
"""

import csv
import glob
import json
import os
import re
import time
from collections import defaultdict
from datetime import datetime, timezone
import psycopg2

LOG_DIR = os.getenv("LOG_DIR", "/var/log/postgresql")
ALERT_FILE = os.path.join(LOG_DIR, "alerts.jsonl")
RESET_SIGNAL_FILE = os.path.join(LOG_DIR, ".sentinel_reset")

DB_HOST = os.getenv("DB_HOST", "db-hardened")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "medvault")
DB_USER = os.getenv("DB_USER", "sec_responder")
DB_PASS = os.getenv("DB_PASS")
if not DB_PASS:
    raise RuntimeError("DB_PASS is not set. Provide it via the environment (see .env.example).")

BRUTE_FORCE_THRESHOLD = int(os.getenv("BRUTE_FORCE_THRESHOLD", "3"))
BRUTE_FORCE_WINDOW_SEC = int(os.getenv("BRUTE_FORCE_WINDOW_SEC", "30"))
POLL_INTERVAL_SEC = float(os.getenv("POLL_INTERVAL_SEC", "0.5"))

PROTECTED_ROLES = {"postgres", "sec_responder", ""}

failed_logins = defaultdict(list)
locked_roles = set()


def emit_alert(alert_type: str, role: str, detail: str, action: str, severity: str = "CRITICAL"):
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "severity": severity,
        "alert_type": alert_type,
        "role": role or "unknown",
        "detail": detail[:300],
        "action": action,
    }
    print(f"[PG-SHIELD ALERT] {json.dumps(record)}", flush=True)
    try:
        with open(ALERT_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
    except OSError as exc:
        print(f"[PG-SHIELD WARN] Unable to write alert file: {exc}", flush=True)


def trigger_lockout(role: str, reason: str) -> str:
    if not role or role in PROTECTED_ROLES:
        return "SKIPPED_PROTECTED_ROLE"
    if role in locked_roles:
        return "ALREADY_LOCKED"
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASS,
            sslmode="require",
            connect_timeout=5,
        )
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SELECT lock_compromised_role(%s, %s);", (role, reason))
            result = cur.fetchone()[0]
        conn.close()
        if str(result).startswith("LOCKED:"):
            locked_roles.add(role)
        return str(result)
    except Exception as exc:
        return f"LOCKOUT_ERROR:{exc}"


def extract_role_from_message(message: str) -> str:
    match = re.search(r'for user "([^"]+)"', message)
    if match:
        return match.group(1)
    match_role = re.search(r'role "([^"]+)"', message)
    if match_role:
        return match_role.group(1)
    return ""


def analyze_row(row: list):
    if len(row) < 14:
        return
    user_name = row[1].strip()
    sql_state = row[12].strip()
    message = row[13].strip()

    if not user_name:
        user_name = extract_role_from_message(message)

    # Rule 1: Brute-force authentication failures (SQLSTATE 28P01)
    if sql_state == "28P01":
        now = time.time()
        failed_logins[user_name] = [
            ts for ts in failed_logins[user_name] if now - ts <= BRUTE_FORCE_WINDOW_SEC
        ]
        failed_logins[user_name].append(now)
        if len(failed_logins[user_name]) >= BRUTE_FORCE_THRESHOLD:
            action = trigger_lockout(user_name, "BRUTE_FORCE_AUTH_FAILURE")
            emit_alert("BRUTE_FORCE_DETECTED", user_name, message, action, severity="CRITICAL")
            failed_logins[user_name].clear()
        return

    # Rule 2: Plaintext connection rejected by pg_hba.conf (SQLSTATE 28000)
    if sql_state == "28000" and "no encryption" in message.lower():
        emit_alert(
            "PLAINTEXT_CONNECTION_REJECTED",
            user_name,
            message,
            "REJECTED_BY_TLS_POLICY",
            severity="HIGH",
        )
        return

    # Rule 3: Unauthorized table/privilege access blocked by RBAC (SQLSTATE 42501)
    if sql_state == "42501":
        if user_name not in PROTECTED_ROLES and re.search(
            r"must be owner of table|permission denied", message, re.IGNORECASE
        ):
            emit_alert(
                "UNAUTHORIZED_ACCESS_ATTEMPT",
                user_name,
                message,
                "BLOCKED_BY_RBAC_AND_LOGGED",
                severity="HIGH",
            )
        return

    # Rule 4: Destructive DDL attempted by non-admin role
    if user_name not in PROTECTED_ROLES and re.search(
        r"\b(DROP\s+TABLE|TRUNCATE\s+TABLE|ALTER\s+ROLE|DROP\s+SCHEMA)\b",
        message,
        re.IGNORECASE,
    ):
        action = trigger_lockout(user_name, "DESTRUCTIVE_DDL_ATTEMPT")
        emit_alert("DESTRUCTIVE_DDL_ATTEMPT", user_name, message, action, severity="CRITICAL")


def check_reset_signal():
    if os.path.exists(RESET_SIGNAL_FILE):
        locked_roles.clear()
        failed_logins.clear()
        try:
            os.remove(RESET_SIGNAL_FILE)
        except OSError:
            pass
        print("[PG-SHIELD] Reset signal received: cleared in-memory lockout cache.", flush=True)


def main():
    print("[PG-SHIELD] DAM Sentinel started. Monitoring PostgreSQL CSV audit logs...", flush=True)
    current_file = None
    processed_rows = 0

    while True:
        check_reset_signal()
        csv_files = sorted(glob.glob(os.path.join(LOG_DIR, "*.csv")))
        if csv_files:
            latest = csv_files[-1]
            if latest != current_file:
                current_file = latest
                processed_rows = 0
                print(f"[PG-SHIELD] Watching audit log: {os.path.basename(current_file)}", flush=True)
            try:
                with open(current_file, "r", encoding="utf-8", errors="ignore") as f:
                    rows = list(csv.reader(f))
                if len(rows) < processed_rows:
                    processed_rows = 0
                for row in rows[processed_rows:]:
                    analyze_row(row)
                processed_rows = len(rows)
            except OSError as exc:
                print(f"[PG-SHIELD WARN] Log read error: {exc}", flush=True)
        time.sleep(POLL_INTERVAL_SEC)


if __name__ == "__main__":
    main()
