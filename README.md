# PG-Shield: Zero-Trust Multi-Tenant Database Security & Automated Intrusion Containment

**Course:** CSSF4017P / CSSF4023P — OS, Application & Cloud Security (PBL Assignment 2)  
**Primary Track:** Track C — Unit III: Database Security (CO3)  
**Secondary Track:** Track D — Unit IV: Application Security (CO4)

---

## 1. What Problem Does PG-Shield Solve?

Most web applications connect to a backend database using a single shared high-privilege account. If an attacker exploits a single application bug (such as an IDOR or SQL injection) or compromises an internal analyst's credentials, they can dump **every customer's raw PII** across all tenants or destroy production tables—often without triggering a single database-level alert.

**PG-Shield** enforces **defense-in-depth inside the database layer itself** using PostgreSQL 16 and a real-time Database Activity Monitoring (DAM) engine:

1. **Mandatory TLS & SCRAM-SHA-256 Authentication** — Rejects unencrypted `hostnossl` network traffic outright.
2. **Row-Level Security (RLS)** — Enforces tenant isolation (`hospital_a` vs. `hospital_b`) directly inside the PostgreSQL query planner, neutralizing cross-tenant IDOR leaks even if application code fails.
3. **Dynamic Data Masking & `pgcrypto` Encryption** — Analysts query a `security_barrier` masked view (`aa***@example.test`, `XXXXXX3210`) with zero access to raw base tables, while sensitive identifiers remain symmetrically encrypted on disk.
4. **Real-Time DAM Sentinel & Automated Containment** — Continuously parses PostgreSQL CSV audit logs, emits structured JSONL alerts, and automatically revokes login privileges (`ALTER ROLE ... NOLOGIN`) and terminates active sessions (`pg_terminate_backend`) via a least-privilege `SECURITY DEFINER` responder.
5. **AES-256 Encrypted Backup & Verified Restore Pipeline** — Automates PBKDF2-derived AES-256 backups, SHA-256 checksum validation, and disaster-recovery restore testing.
6. **Live Interactive Security Command Console** — A zero-dependency FastAPI dashboard (`http://localhost:8080`) for live before-vs-after presentations and one-click demo resets.

---

## 2. Quick Start

### Prerequisites
- Docker Desktop / Docker Engine with Docker Compose v2
- Python 3.10+ (optional, only if running the standalone CLI simulator outside Docker)

### 1. Configure Local Secrets (Required)
Credentials are no longer hard-coded in `docker-compose.yml` or the application code. Copy the template and replace every `CHANGE_ME` value:
```bash
cp .env.example .env
$EDITOR .env
```
`.env` is git-ignored — never commit it. The role passwords in `.env.example` mirror the synthetic fixtures in `db/01_init_hardened.sql` and `tests/attack_simulator.py`; they are public lab values, not real secrets.

### 2. Launch the Entire Lab
```bash
docker compose up -d --build
```

All published ports bind to `127.0.0.1` only (insecure DB `5433`, hardened DB `5434`, dashboard `8080`), so nothing is reachable from the LAN or the public internet.

Verify all 4 containers are healthy:
```bash
docker compose ps
```

### Option A: Interactive Web Dashboard (Recommended for Live Presentation)
Open **`http://localhost:8080`** in your browser:
1. Click **Run 5-Attack Comparison** to execute all 5 exploits simultaneously against `db-insecure` (Before) and `db-hardened` (After).
2. Switch tabs in the **Live Data Access & Masking Inspector** to prove RLS tenant isolation, dynamic data masking, and `pgcrypto` ciphertext storage.
3. Watch **Real-Time DAM Sentinel Alerts & Auto-Lockouts** populate automatically.
4. Click **Reset Demo State** anytime to unlock roles and restore `db-insecure` for another live run.

### Option B: CLI Attack Simulator & Encrypted Backup Pipeline
```bash
# Load the git-ignored lab secrets into your shell first
set -a; . ./.env; set +a

# Watch DAM Sentinel alerts in Terminal 1
docker logs -f pgshield-sentinel

# Run CLI Before-vs-After comparison in Terminal 2
python3 -m venv .venv && source .venv/bin/activate
pip install -r tests/requirements.txt
python tests/attack_simulator.py

# Inspect immutable containment ledger in PostgreSQL
docker exec pgshield-hardened psql -U postgres -d medvault -c "SELECT * FROM security_incidents;"

# Run AES-256 encrypted backup & automated restore verification
sh scripts/encrypted_backup.sh
```

---

## 3. Project Structure
```text
pg-shield/
├── docker-compose.yml         # 4-service lab stack (insecure, hardened, sentinel, dashboard)
├── Makefile                   # One-line commands (make up, make test, make backup, make reset)
├── .env.example               # Environment template — copy to .env (git-ignored)
├── db/
│   ├── Dockerfile.pg          # PostgreSQL 16 Alpine + OpenSSL
│   ├── entrypoint_hardened.sh # Runtime TLS certificate generation & strict permissions
│   ├── 02_hba.sh              # Enforces hostssl + scram-sha-256; rejects hostnossl
│   ├── init_insecure.sql      # Baseline vulnerable schema (synthetic dummy data)
│   └── 01_init_hardened.sql   # Hardened schema: pgcrypto, RLS, masking view, RBAC, containment
├── sentinel/
│   ├── Dockerfile             # Non-root Python 3.12 container
│   └── dam_sentinel.py        # Real-time CSV audit analyzer & automated role lockout engine
├── dashboard/
│   ├── Dockerfile             # Non-root FastAPI web server container
│   ├── app.py                 # API endpoints for live testing, inspection, and demo reset
│   └── static/index.html      # Offline-capable dark-mode security console UI
├── tests/
│   └── attack_simulator.py    # Standalone CLI exploit comparison & JSON evidence exporter
├── scripts/
│   ├── encrypted_backup.sh    # AES-256-CBC + SHA-256 backup & restore verification script
│   └── reset_demo.sh          # One-command lab reset helper
└── docs/
    └── DEMO_RUNBOOK.md        # Step-by-step presentation & PBL screenshot checklist
```

---

## 4. Ethical Boundaries & Safety Notice
- **Local Isolation Only:** `db-insecure` is intentionally vulnerable for side-by-side educational comparison and MUST NEVER be exposed to the public internet.
- **Synthetic Data Only:** All patient records use fictional `.test` domains and synthetic IDs (`DEMO-ID-xxxx`). Zero real personal data is stored or processed.
- **Zero Cost:** Built 100% with free, open-source software (PostgreSQL 16, OpenSSL, Python, FastAPI, Docker).
