# PG-Shield Live Presentation & PBL Evidence Runbook

Use this checklist when recording screenshots for your PBL Assignment 2 Report (Sections 5 & 6) and rehearsing your 10–12 slide presentation.

## Pre-Presentation Checklist (2 Minutes Before Demo)
1. Run `docker compose up -d --build` and confirm all 4 containers show `Up (healthy)` via `docker compose ps`.
2. Open `http://localhost:8080` in your browser and confirm both Baseline DB and Hardened DB show `ONLINE`.
3. Click **Reset Demo State** once to ensure clean roles before your faculty watches.

## 6 Essential Evidence Screenshots to Capture
1. **Container Topology:** Terminal output of `docker compose ps` showing `pgshield-insecure`, `pgshield-hardened`, `pgshield-sentinel`, and `pgshield-dashboard`.
2. **Before vs. After Attack Matrix:** Either the web console matrix at `http://localhost:8080` after clicking **Run 5-Attack Comparison** OR the terminal output of `python tests/attack_simulator.py` showing 5/5 `VULNERABLE` on port 5433 vs. 5/5 `PROTECTED` on port 5434.
3. **Real-Time DAM Sentinel Alerts:** Output of `docker logs pgshield-sentinel` showing structured `CRITICAL` JSONL alerts for `BRUTE_FORCE_DETECTED`, `UNAUTHORIZED_ACCESS_ATTEMPT`, and `DESTRUCTIVE_DDL_ATTEMPT`.
4. **Immutable Incident Ledger:** Output of:
   ```bash
   docker exec pgshield-hardened psql -U postgres -d medvault -c "SELECT * FROM security_incidents;"
   ```
   proving automated `ROLE_LOCKED_AND_SESSIONS_TERMINATED`.
5. **RLS, Masking & Encryption Proof:** Screenshots of the 3 tabs in the Dashboard Inspector (`Analyst Masked View`, `Tenant A RLS Scoped`, and `Encrypted Storage`).
6. **Encrypted Backup & Restore Verification:** Output of `sh scripts/encrypted_backup.sh` showing AES-256 archive creation, `OK` SHA-256 integrity verification, and `restored_patient_rows = 6`.

## Anticipated Viva Questions & Crisp Answers
- **Q: Why use `SECURITY DEFINER` with `SET search_path = pg_catalog, public`?**  
  *A: It lets the `sec_responder` service account execute ONLY the `lock_compromised_role()` containment function without granting it full superuser privileges, while locking `search_path` prevents schema-hijacking attacks.*
- **Q: Why add `WITH (security_barrier = true)` to the dynamic masking view?**  
  *A: Without `security_barrier`, PostgreSQL's query planner could push a user-supplied leaky function ahead of view filtering/masking. Setting `security_barrier = true` prevents side-channel data extraction.*
- **Q: Why not rely solely on application-layer authorization?**  
  *A: Application bugs (IDOR, broken middleware, SQLi) and direct analyst connections bypass app logic. Enforcing RLS, RBAC, masking, and DAM inside PostgreSQL establishes true defense-in-depth.*
- **Q: What is the main remaining limitation?**  
  *A: In this zero-cost local lab, the `pgcrypto` symmetric key and backup passphrase are supplied via lab scripts/env vars. In enterprise production, keys should be managed and rotated via a dedicated KMS or HashiCorp Vault.*
