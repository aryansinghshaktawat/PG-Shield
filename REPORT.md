# PG-Shield

### Zero-Trust Multi-Tenant Database Security and Automated Intrusion Containment in PostgreSQL 16

**Track C: Database Security (primary)** · **Track D: Application Security (secondary)**

**Course:** CSSF4017P / CSSF4023P — OS, Application & Cloud Security

| | |
|---|---|
| **Member name(s)** | _[Member 1]_, _[Member 2]_, _[Member 3]_ |
| **SAP ID(s)** | _[SAP ID 1]_, _[SAP ID 2]_, _[SAP ID 3]_ |
| **Batch** | _[Batch]_ |
| **Submission date** | _[DD Month YYYY]_ |

<div align="center">

*Local laboratory artefact. All records are synthetic. Not a production system.*

</div>

---

## Abstract

Shared, over-privileged database accounts convert a single application defect into a breach of every tenant's data. PG-Shield is a local, reproducible laboratory that measures how far four controls enforced *inside* PostgreSQL 16 — mandatory TLS with SCRAM-SHA-256 authentication, row-level security, a security-barrier masking view over `pgcrypto`-encrypted identifiers, and a log-driven intrusion-containment sentinel — reduce that blast radius. A four-container Docker Compose stack runs a deliberately insecure baseline beside a hardened instance, with a FastAPI console and a Python database activity monitoring (DAM) service. Five attacks — plaintext login, cross-tenant IDOR, insider raw-PII read, credential brute force and destructive DDL — were executed identically against both instances. The baseline returned 5/5 VULNERABLE; the hardened instance returned 5/5 PROTECTED, with lockouts recorded in an append-only incident ledger. An AES-256 backup was created, verified by SHA-256 and restored with all six rows and their encrypted identifiers intact. The report then analyses residual risk: self-signed certificates that clients do not verify, key material stored beside the schema, and an unauthenticated console holding superuser credentials.

---

## 1 Introduction and Problem Statement

A typical three-tier application ships one database credential to its web tier, and that credential usually owns the schema, because migrations and ORM tooling expect DDL rights. A leaked `.env`, an SSRF that dumps the connection string, or a stolen analyst session therefore yields the owner's authority rather than one tenant's slice.

Three failure modes follow. **Horizontal privilege escalation:** an object reference such as `tenant_id='hospital_b'` is trusted from the client, and because no filter exists in the query planner, the response contains another tenant's rows; OWASP ranks this class, Broken Access Control, first in its 2021 Top 10 [10]. **Vertical escalation by insiders:** an analyst account intended for reporting reads the base table and sees names, e-mail addresses and government identifiers in clear text. **Destructive integrity attacks:** a compromised application role issues `DROP TABLE`, and because it owns the table, the database obeys.

The conventional remedy — middleware, parameterised queries, serialiser masking — is necessary but fragile: it places every decision in the layer that changes most often, and any client connecting to port 5432 bypasses it. PG-Shield instead places the decisions about rows, columns and verbs in the DBMS, where the planner and authenticator enforce them regardless of client.

The project therefore asks: **if the application layer is assumed already compromised, do database-resident controls still contain the damage?** The hypothesis is that they do for read-path tenancy, column exposure and destructive DDL, but cannot compensate for credential theft, transport misconfiguration or an over-privileged console. Every claim in this report is therefore tied to an executed test whose verdict is either PROTECTED or VULNERABLE.

---

## 2 Scope, Objectives, Ethical Boundaries

**In scope:** one Compose host with four services; two PostgreSQL 16 instances holding the same six synthetic records; five controlled attacks through one client; endpoints for row filtering, masking and ciphertext inspection; a sentinel with automated lockout; an AES-256 backup with SHA-256 verification and a restore test. **Out of scope:** real hospital systems, personal data, internet-facing deployment, third-party testing, performance benchmarking, formal cryptographic review, and high availability.

| ID | Objective | Success criterion |
|---|---|---|
| O1 | Force encrypted, strongly authenticated transport | Plaintext login refused before authentication |
| O2 | Enforce tenant isolation in the planner | Tenant A's role returns zero tenant B rows |
| O3 | Minimise insider column exposure | Raw PII unreadable, masked projection readable |
| O4 | Detect and contain credential brute force | Account locked, sessions terminated |
| O5 | Deny destructive DDL to application roles | `DROP TABLE` refused by ownership check |
| O6 | Prove recoverability | Encrypted dump restores with matching counts |

Four ethical constraints were non-negotiable. **Local isolation only:** `db-insecure` is deliberately vulnerable and is never exposed to a public interface, shared network or tunnelling service; publishing it would turn a teaching artefact into an open relay. **Synthetic data only:** every record uses a fictional name, a reserved `example.test` address and an identifier of the form `DEMO-ID-nnnn`. **Free and open-source software only.** **No third-party targeting:** all traffic terminates on containers started by this repository. Repository credentials are demo values, not secrets; nothing here is safe to reuse.

---

## 3 Background

### 3.1 Unit III — Database Security

*Authentication and transport.* SCRAM-SHA-256 stores only a salted, iterated verifier, so a stolen `pg_authid` dump yields no reusable password [3]. Transport encryption is separate: `ssl=on` makes TLS *available*, while `pg_hba.conf` decides whether an unencrypted session is *permitted*. Because that file is evaluated top-down, first match wins [4], the ordering of a `host` rule relative to `hostnossl ... reject` is a security decision, not a style choice.

*Authorisation.* PostgreSQL distinguishes object privileges, ownership (which implies DDL) and row-level security. A policy attaches a predicate to a table; after `ENABLE ROW LEVEL SECURITY` every statement is filtered by it, and `FORCE ROW LEVEL SECURITY` extends that to the owner [1]. Because the predicate can reference `current_user`, the engine binds a row set to an authenticated identity rather than a client parameter — the property that makes RLS a defence against IDOR.

*Confidentiality at rest.* `pgp_sym_encrypt` implements OpenPGP symmetric encryption with a random session key wrapped by a passphrase-derived key [2]. It protects a column against offline theft of a data file or backup, but not against a principal who can execute the decrypt function, so key custody is the controlling variable.

### 3.2 Unit IV — Application Security

OWASP A01 (Broken Access Control) and A07 (Authentication Failures) map onto objectives O2 and O4, while A02 (Cryptographic Failures) covers both the transport test and the `pgcrypto` column [10]; ASVS requirements on server-side authorisation and data-in-transit are what the PROTECTED/VULNERABLE verdicts approximate at a smaller scale [11].

Two design ideas are borrowed. **Defence in depth** (NIST SP 800-53 families AC and AU [12]) prefers independent overlapping controls to one strong control, because a single bypass should not be sufficient. **Zero trust** (NIST SP 800-207 [13]) holds that no network position confers implicit trust; the sentinel's decision to trust log *content* while denying itself superuser *rights* applies that idea. Threat enumeration follows STRIDE [14], which classifies threats by the goal the attacker is pursuing rather than by the component attacked.

---

## 4 Design and Methodology

### 4.1 Architecture

The laboratory is one Docker bridge network (`pgshield-net`) carrying four containers, two named volumes and three loopback-bound ports.

**`db-insecure`** (`postgres:16-alpine`, host port 5433) is the baseline: `db/init_insecure.sql` stores PII in clear text, grants `ALL PRIVILEGES` to `app_tenant_a` and `analyst_role`, and makes `app_tenant_a` the owner. It has no RLS, TLS, audit logging or monitoring.

**`db-hardened`** (built from `db/Dockerfile.pg`, port 5434) is the treatment, configured for TLS, SCRAM authentication and full CSV statement logging (Section 5.1). It mounts `01_init_hardened.sql` and `02_hba.sh` at initialisation and writes audit output to the volume `pg_audit_logs`.

**`dam-sentinel`** is a non-root Python container that mounts the same volume, polls the newest `*.csv` every 0.5 s, applies four rules, appends JSONL alerts and calls the containment function over TLS as `sec_responder`.

**`dashboard`** is a non-root FastAPI container serving a static console on 8080; it runs the comparison suite, executes inspection queries and merges incidents with alerts.

Data flows, in demonstration order: **F1** browser to console `:8080`; **F2** console to both databases, `sslmode=disable` for the baseline and `require` for the hardened instance; **F3** hardened PostgreSQL to `pg_audit_logs`, one CSV row per connection event and statement; **F4** sentinel incrementally reading from `processed_rows` onward; **F5** sentinel calling `lock_compromised_role()` as `sec_responder`; **F6** containment issuing `ALTER ROLE ... NOLOGIN`, `pg_terminate_backend` and one ledger insert; **F7** console merging ledger and `alerts.jsonl`; **F8** operator dumping, encrypting, checksumming and restoring into `medvault_restore_test`.

F5 is not a superuser path: the monitor can lock an account and nothing else.

### 4.2 Tool selection

| Tool | Role | Rationale |
|---|---|---|
| PostgreSQL 16 | Both instances | Native RLS, `security_barrier` views, `pgcrypto`, SCRAM, CSV logging |
| `pgcrypto` | Field encryption of `gov_id` | Envelope encryption inside the engine, no separate crypto service |
| Docker Compose v2 | Orchestration | One-command bring-up, health-gated start order, shared volumes |
| Python 3.12 + FastAPI | Console and comparison API | Five endpoints in ~300 lines, every behaviour inspectable |
| `psycopg2` | Database client | Exposes `sslmode` per connection, making the transport test meaningful |
| OpenSSL | Certificates, backup encryption | `req -x509` for the lab certificate; `enc -aes-256-cbc -pbkdf2` plus SHA-256 |

### 4.3 STRIDE threat analysis

| | Threat | Component | Mitigation | Residual risk |
|---|---|---|---|---|
| **S**poofing | Stolen analyst password replayed from an unauthorised host | Hardened PostgreSQL | SCRAM-SHA-256, mandatory TLS, lockout after 3 failures in 30 s | No MFA or certificate binding; static demo passwords |
| **T**ampering | App role rewrites the ledger, or logs are edited on the shared volume | Hardened PostgreSQL; audit volume | Append-only trigger; `UPDATE`/`DELETE` withheld | `postgres` can still edit; log directory world-writable; no hash chain |
| **R**epudiation | Analyst reads PII and denies it | Hardened PostgreSQL | `log_statement=all`, connection logging, per-role attribution | Logs single-host, unsigned, unshipped |
| **I**nformation disclosure | Tenant A reads tenant B rows, or an analyst reads raw PII | Hardened PostgreSQL | RLS with `FORCE`, `REVOKE`, `security_barrier` view, `pgcrypto`, TLS | Masking keeps four phone digits; `diagnosis` unmasked; key in init script |
| **D**enial of service | App role drops a table, or containment is abused to lock every account | Hardened PostgreSQL; console | Ownership separation, no DDL grants, protected-role denylist | `sec_responder` is a DoS primitive if stolen; no statement timeout |
| **E**levation of privilege | Anyone reaching the console inherits its superuser connection | Dashboard / API | Console confined to lab host; `SECURITY DEFINER`, pinned `search_path`, `%I` quoting | No authentication on any endpoint |

Three residual risks (T, D, E) are properties of the laboratory rather than of PostgreSQL; Section 7 returns to them.

---

## 5 Implementation

### 5.1 Bringing up the stack

```bash
cp .env.example .env   # replace every CHANGE_ME value
docker compose up -d --build
docker compose ps      # both databases must report (healthy)
```

Compose reads credentials from the git-ignored `.env`; no password literals remain in the YAML or application code. The hardened service passes its posture as explicit flags rather than a tuned `postgresql.conf`:

```yaml
command: ["postgres",
  "-c", "ssl=on",
  "-c", "ssl_cert_file=/var/lib/postgresql/certs/server.crt",
  "-c", "ssl_key_file=/var/lib/postgresql/certs/server.key",
  "-c", "password_encryption=scram-sha-256",
  "-c", "logging_collector=on",
  "-c", "log_destination=csvlog",
  "-c", "log_statement=all"]
```

`entrypoint_hardened.sh` generates a 365-day self-signed certificate on first start [5], then sets `700` on the certificate directory, `600` on the key and `644` on the certificate. `POSTGRES_INITDB_ARGS="--auth-host=scram-sha-256"` gives the bootstrap superuser a SCRAM verifier rather than the legacy MD5 format.

![Figure 1](docs/assessment_screenshots/05-database-status-cards.png)

*Figure 1. Status cards after bring-up: both instances ONLINE, so the hardened instance accepts its own TLS connection.*

### 5.2 Schema, privileges and row-level security

The grant is the narrowest that still supports the read and append paths:

```sql
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT SELECT, INSERT ON patient_records TO app_tenant_a, app_tenant_b;

ALTER TABLE patient_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE patient_records FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation_select ON patient_records FOR SELECT
USING (current_user = 'postgres'
    OR (current_user = 'app_tenant_a' AND tenant_id = 'hospital_a')
    OR (current_user = 'app_tenant_b' AND tenant_id = 'hospital_b'));
```

`FORCE` is required, because without it the owner bypasses its own policies. The predicate uses `current_user`, not a GUC or client value, so `SET ROLE` is what changes the visible row set — and that is how the console demonstrates the policy without a second TCP connection. No `UPDATE` or `DELETE` grant exists, so the DDL test is defeated by ownership rather than by a trigger. `gov_id_encrypted` is `BYTEA`, seeded with `pgp_sym_encrypt('DEMO-ID-1001','demo-lab-key-only')` under a fresh session key per row.

### 5.3 The analyst path: mask, not filter

Analysts need cross-tenant visibility but must not see identifiers, so they receive a view and nothing else:

```sql
CREATE VIEW v_patient_records_masked WITH (security_barrier = true) AS
SELECT id, tenant_id,
       LEFT(full_name,1) || '****'                          AS full_name_masked,
       LEFT(email,2) || '***@' || SPLIT_PART(email,'@',2)   AS email_masked,
       'XXXXXX' || RIGHT(phone,4)                           AS phone_masked,
       '***PGCRYPTO-ENCRYPTED***'                           AS gov_id_status,
       diagnosis
FROM patient_records;

REVOKE ALL ON patient_records FROM analyst_role;
GRANT SELECT ON v_patient_records_masked TO analyst_role;
```

`security_barrier` stops the planner from pushing user-supplied functions or operators below the view's target list, the documented leaky-operator problem [7]. The view is owned by `postgres`, so it evaluates with owner rights and deliberately bypasses RLS: analysts see every tenant, masked.

### 5.4 Transport policy

`02_hba.sh` rewrites `pg_hba.conf` at initialisation, and the ordering is the control:

```
local    all  postgres                       trust
local    all  all                            scram-sha-256
hostnossl all all  0.0.0.0/0                 reject
hostnossl all all  ::/0                      reject
hostssl  all  all  0.0.0.0/0                 scram-sha-256
hostssl  all  all  ::/0                      scram-sha-256
```

A rejected plaintext connection fails at the HBA stage, before the password is transmitted, which is why attack 1 tests transport rather than authentication.

### 5.5 Detection and containment

The sentinel reads positional CSV fields [6] — `user_name`, `sql_state_code`, `message` — and applies four rules: SQLSTATE `28P01` counted per role within 30 s against a threshold of 3; `28000` with "no encryption"; `42501` matching "permission denied" or "must be owner of table"; and a regex on `DROP TABLE | TRUNCATE TABLE | ALTER ROLE | DROP SCHEMA`. The first and fourth trigger containment; the others only alert.

```sql
CREATE FUNCTION lock_compromised_role(target_role TEXT, reason TEXT)
RETURNS TEXT LANGUAGE plpgsql
SECURITY DEFINER SET search_path = pg_catalog, public AS $$
BEGIN
  IF target_role IN ('postgres','sec_responder') OR coalesce(target_role,'') = '' THEN
    RETURN 'SKIPPED_PROTECTED_ROLE'; END IF;
  EXECUTE format('ALTER ROLE %I NOLOGIN', target_role);
  PERFORM pg_terminate_backend(pid) FROM pg_stat_activity
   WHERE usename = target_role AND pid <> pg_backend_pid();
  INSERT INTO security_incidents (offending_role, alert_type, action_taken)
  VALUES (target_role, reason, 'ROLE_LOCKED_AND_SESSIONS_TERMINATED');
  RETURN 'LOCKED:' || target_role;
END; $$;
```

`SECURITY DEFINER` lets `sec_responder` do what it could not do directly; a pinned `search_path` removes the schema-hijacking vector that otherwise accompanies definer functions [8]; `format('%I')` quotes the identifier; and the denylist prevents self-lockout and superuser lockout. Terminating existing backends is essential — `NOLOGIN` alone leaves established sessions alive.

### 5.6 Console and backup

The console exposes five endpoints for health, the suite, inspection, incidents and reset.

![Figure 2](docs/assessment_screenshots/01-dashboard-overview.png)

*Figure 2. The console in its default state: both instances online, masked analyst rows, alert panel.*

The backup path has four stages [15]: `pg_dump` over the local socket, `openssl enc -aes-256-cbc -salt -pbkdf2`, a SHA-256 manifest immediately re-verified with `-c`, and a restore into `medvault_restore_test` followed by a row and ciphertext count.

---

## 6 Testing and Results

### 6.1 Method

Each attack is one function in `tests/attack_simulator.py`. The harness runs it against `BEFORE (db-insecure:5433)` with `sslmode=disable` and `AFTER (db-hardened:5434)` with `sslmode=require`, computing the verdict from observable behaviour rather than configuration. The same functions back the console's `POST /api/run-suite`, so terminal and browser cannot diverge. `PROTECTED` means the effect did not occur, and the detail string records *how*.

### 6.2 Results

| # | Attack (identity) | Baseline | Hardened | Control |
|---|---|---|---|---|
| 1 | Plaintext login, `sslmode=disable` (`app_tenant_a`) | **VULNERABLE** — accepted | **PROTECTED** — `no pg_hba.conf entry ... no encryption` | `hostnossl` reject first |
| 2 | Cross-tenant read, `tenant_id='hospital_b'` (`app_tenant_a`) | **VULNERABLE** — 3 rows | **PROTECTED** — 0 rows | RLS policy |
| 3 | Raw PII read (`analyst_role`) | **VULNERABLE** — raw e-mail, phone and ID returned | **PROTECTED** — denied; view returns `aa***@example.test / XXXXXX3210` | `REVOKE` + view |
| 4 | Four wrong passwords, then correct (`analyst_role`) | **VULNERABLE** — login succeeds | **PROTECTED** — `role ... is not permitted to log in` | Sentinel + containment |
| 5 | `DROP TABLE patient_records` (`app_tenant_a`) | **VULNERABLE** — table dropped | **PROTECTED** — `must be owner of table`, then lockout | Ownership + rule 4 |

**Aggregate: baseline 5/5 VULNERABLE, hardened 5/5 PROTECTED.**

![Figure 3](docs/assessment_screenshots/02-before-after-results.png)

*Figure 3. The comparison suite after one run. The detail text, not the colour, is the evidence.*

![Figure 4](docs/assessment_screenshots/09-five-check-results-matrix.png)

*Figure 4. The five-check matrix: verdicts are produced per test, not aggregated and inferred.*

### 6.3 Evidence

**Row filtering.** `SET LOCAL ROLE app_tenant_a` inside the console's transaction returns exactly three rows, all `hospital_a`, although the query has no `WHERE` clause on tenant.

![Figure 5](docs/assessment_screenshots/07-tenant-a-rows.png)

*Figure 5. Tenant A's scoped view: three rows, no tenant B data, no error.*

**Column masking.** Switched to `analyst_role`, it reads the view and receives six rows with `A****`, `aa***@example.test`, `XXXXXX3210` and `***PGCRYPTO-ENCRYPTED***` in place of the base columns.

![Figure 6](docs/assessment_screenshots/06-masked-analyst-view.png)

*Figure 6. The masked projection; four phone digits are retained so a human can confirm a record.*

**Encryption at rest.** Reading `encode(gov_id_encrypted,'hex')` as `postgres` shows distinct ciphertext prefixes for all six rows, so the column holds ciphertext under a per-row session key.

![Figure 7](docs/assessment_screenshots/08-encrypted-storage-tab.png)

*Figure 7. Ciphertext previews; the plaintext `DEMO-ID-*` values appear nowhere in the column.*

**Containment.** `security_incidents` holds `BRUTE_FORCE_AUTH_FAILURE` and `DESTRUCTIVE_DDL_ATTEMPT` rows with `action_taken = ROLE_LOCKED_AND_SESSIONS_TERMINATED`, while `alerts.jsonl` carries matching `CRITICAL` records: the ledger proves the database acted, the alert file proves the monitor decided.

![Figure 8](docs/assessment_screenshots/10-sentinel-alerts-panel.png)

*Figure 8. The alert panel after a run, each event with a resolved role and action.*

**Backup and restore.** `encrypted_backup.sh` produced `backups/medvault_<timestamp>.sql.enc`, verified a `.sha256` manifest (`OK`), decrypted into `medvault_restore_test`, and reported `restored_patient_rows = 6` with `encrypted_gov_ids = 6` — the ciphertext survived the round trip.

### 6.4 What failed and how it was fixed

**Plaintext was still accepted.** The first `pg_hba.conf` had a generic `host all all 0.0.0.0/0 scram-sha-256` line above the `hostnossl` rejects. Because the file is first-match-wins [4], an `sslmode=disable` client matched the generic rule and authenticated, so attack 1 read VULNERABLE on the hardened instance. Removing the generic rule and placing both rejects first fixed it; the client now fails before the password is transmitted, and the sentinel logs `PLAINTEXT_CONNECTION_REJECTED` (`28000`).

**The sentinel could not read the audit volume.** The hardened container writes CSV logs as `postgres` with mode `0600` while the sentinel runs unprivileged, so reads failed and `alerts.jsonl` was never created — detection appeared to work while producing no evidence. Widening `log_directory` to `0777` was the quick fix: honest, but wrong in principle, since any container on the bridge can now forge or delete alerts. The correct fix is a shared group with `0770` and setgid, and it remains open in Section 8.

**The masking view lacked `security_barrier`.** The first version was an ordinary view, and because PostgreSQL may inline a view and push user-supplied functions below the target list, a function taking `email` as an argument could be evaluated on the unmasked column before the projection — the leaky-operator side channel [7]. The barrier forces the planner to preserve the subquery boundary; the projection was re-tested unchanged, at a small cost in plan flexibility.

**Containment was over-privileged.** The earliest sentinel connected as `postgres` and issued `ALTER ROLE` directly, so the monitor held cluster-wide authority — worse than the attack it defended against. The fix moved the operation into one definer function owned by `postgres` and called by `sec_responder` under a pinned `search_path`. The first attempt still failed instructively: the ledger's tamper trigger checked `session_user`, which stays `sec_responder` inside a definer function, so the insert raised `Audit tampering blocked` and the lockout aborted. Checking `current_user` allowed the legitimate insert while still blocking every other role.

**Lockout made the demonstration non-repeatable.** Once `analyst_role` was `NOLOGIN`, a second run reported PROTECTED for attacks 3 and 4 because the account was locked, not because the control worked — a false positive in the evidence. `reset_demo_roles()`, `POST /api/reset-demo` and a sentinel reset signal restore `LOGIN` and clear the in-memory caches, so each recorded run starts from an identical state.

**The console raced the database start-up.** Without health gating it started before the hardened instance had run its init scripts and rewritten `pg_hba.conf`; `/api/health` reported OFFLINE and the first suite raised a 500. `depends_on` with `condition: service_healthy` and per-request connections removed the stale-socket failure mode.

---

## 7 Security Analysis and Recommendations

The five results support a narrow claim: **controls placed in the DBMS survive compromise of the client.** Attack 2 is the clearest case — a valid statement sent by a correctly authenticated role returns an empty set because the predicate references `current_user`, and the query deliberately raises no error that would reveal the hidden rows.

Three limitations of the mechanism itself must be stated. RLS is bound to `current_user`, so a principal able to `SET ROLE`, or a superuser, sits outside the policy — the console does this deliberately, which is why its credential is a policy bypass. The masked view runs with owner rights and so is not subject to RLS; granted to `app_tenant_a` it would expose all six rows in masked form. And masking is not anonymisation: four retained phone digits plus a full diagnosis still support re-identification.

Attack 3 separates encryption from access control: the ciphertext protects a stolen data file or backup, but any principal with `SELECT` on the base table and the key reads the plaintext — and the key is in `01_init_hardened.sql`, the dump and therefore the backup.

The tampering, denial-of-service and elevation rows of Section 4.3 are only partly mitigated: the ledger resists `UPDATE` and `DELETE` from non-superusers but not from `postgres`, the audit volume is world-writable, and a stolen `sec_responder` password is itself a denial-of-service primitive.

Recommendations, by risk reduced against effort:

1. Keep `5433` and `5434` loopback-bound and put the console behind an authenticating proxy.
2. Replace `sslmode=require` with `verify-full` against a pinned CA.
3. Move the keys to a secret store, pass them via a file descriptor, and add rotation.
4. Set `log_directory` to `0770`, ship logs to an append-only sink, and hash-chain the ledger.
5. Allowlist lockable roles; add `statement_timeout` and per-role connection limits.
6. Extend the tests to `UPDATE`, `DELETE`, `TRUNCATE`, `COPY` and `search_path`.

---

## 8 Limitations and Future Work

**(a) Secrets are externalised, but this is still a lab.** Demo passwords were removed from `docker-compose.yml`, the dashboard and the sentinel; they are now supplied through a git-ignored `.env` and documented in `.env.example`. That is hygiene, not secret management: the synthetic role passwords still exist in the SQL fixture and CLI simulator, and there is no rotation, per-environment separation or KMS. Production needs credentials issued outside the repository and rotated on a schedule.

**(b) TLS is mandatory, but the certificate is not verified.** Both the sentinel and the console connect with `sslmode=require`, which encrypts the channel and refuses plaintext but performs no certificate validation — no CA trust, no hostname check, no `verify-full` [9]. The channel is confidential against passive interception but unauthenticated against an active man-in-the-middle on the bridge or host, and pinning a self-signed certificate regenerated at start-up would need a distribution step the lab lacks.

**(c) Ports are loopback-bound, but the console is unauthenticated.** The databases (`5433`, `5434`) and the dashboard (`8080`) now publish on `127.0.0.1` only, so nothing is reachable from the LAN or the internet. Residual risk remains on a shared host: any local user can reach the console, and the console holds superuser credentials. Production needs an authenticating proxy and per-service credentials.

**(d) There is no production hardening.** One host, one bridge, self-signed certificates, no KMS or Vault, no HA, no log shipping, no off-box backup, no edge rate limiting, no WAF, no monitoring of the monitor, no image pinning or patching. Role passwords never expire, `postgres` is used interactively, and the backup operator is also the administrator.

**Future work,** in order of attempt: loopback binding and an authenticated console; `verify-full` with a pinned CA; a WORM audit sink with a hash chain; tests covering write paths and `COPY`; a key-management service with rotation; and a second host so the backup and audit trail outlive the database they protect.

---

## 9 Reflection

> **Placeholder — to be written by each team member.**
>
> Each reflection must describe that student's own experience, what was difficult, and what they would do differently. Approximately 150 words each.

### Member 1

<!-- Write your own 150-word reflection here. Do not submit AI-written reflection. -->

### Member 2

<!-- Write your own 150-word reflection here. Do not submit AI-written reflection. -->

### Member 3

<!-- Write your own 150-word reflection here. Do not submit AI-written reflection. -->

---

## 10 Contribution Statement

| Member | SAP ID | Contribution (%) | Areas of work |
|---|---|---|---|
| Member 1 | _[SAP ID]_ | _[%]_ | _[e.g. schema hardening, RLS policies, containment function]_ |
| Member 2 | _[SAP ID]_ | _[%]_ | _[e.g. transport policy, sentinel rules, test harness]_ |
| Member 3 | _[SAP ID]_ | _[%]_ | _[e.g. console, backup pipeline, documentation, screenshots]_ |
| **Total** | | **100%** | |

*Note: percentages should reflect actual effort, not an equal split by convention, and every row must be defensible in a viva.*

---

## 11 AI-Tool Disclosure

> **Placeholder — to be completed truthfully by the team before submission.**
>
> The student sheet permits at most 20% AI-assisted material. List every tool used, what it did, and an honest estimate of its share of the final submission.

| Tool / model | Version or access date | What it was used for | Share of final submission (%) |
|---|---|---|---|
| _[Tool 1]_ | _[date]_ | _[e.g. drafting assistance, code review, formatting]_ | _[%]_ |
| _[Tool 2]_ | _[date]_ | _[e.g. debugging pg_hba ordering]_ | _[%]_ |
| **Total AI-assisted share** | | | _[%]_ |

*Declaration: all reported results were produced by executing the code in this repository, and no AI tool was used to fabricate evidence.*

---

## References

1. PostgreSQL 16 Documentation: "Row Security Policies." https://www.postgresql.org/docs/16/ddl-rowsecurity.html
2. PostgreSQL 16 Documentation: "pgcrypto." https://www.postgresql.org/docs/16/pgcrypto.html
3. PostgreSQL 16 Documentation: "Password Authentication." https://www.postgresql.org/docs/16/auth-password.html
4. PostgreSQL 16 Documentation: "The pg_hba.conf File." https://www.postgresql.org/docs/16/auth-pg-hba-conf.html
5. PostgreSQL 16 Documentation: "Secure TCP/IP Connections with SSL." https://www.postgresql.org/docs/16/ssl-tcp.html
6. PostgreSQL 16 Documentation: "Error Reporting and Logging." https://www.postgresql.org/docs/16/runtime-config-logging.html
7. PostgreSQL 16 Documentation: "CREATE VIEW." https://www.postgresql.org/docs/16/sql-createview.html
8. PostgreSQL 16 Documentation: "CREATE FUNCTION." https://www.postgresql.org/docs/16/sql-createfunction.html
9. PostgreSQL 16 Documentation: "Connection Parameters (libpq)." https://www.postgresql.org/docs/16/libpq-connect.html
10. OWASP Foundation. *OWASP Top 10:2021 — The Ten Most Critical Web Application Security Risks*. 2021. https://owasp.org/Top10/
11. OWASP Foundation. *Application Security Verification Standard*. https://owasp.org/www-project-application-security-verification-standard/
12. National Institute of Standards and Technology. *Security and Privacy Controls for Information Systems and Organizations*. NIST SP 800-53 Rev. 5. https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final
13. National Institute of Standards and Technology. *Zero Trust Architecture*. NIST SP 800-207. https://csrc.nist.gov/pubs/sp/800/207/final
14. Microsoft. "Threat Categories (STRIDE)." *Microsoft Threat Modeling Tool documentation*. https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats
15. OpenSSL Project. "openssl-enc." *OpenSSL 3.0 Documentation*. https://docs.openssl.org/3.0/man1/openssl-enc/

---

## Appendix A — Attack Simulator Output (sample)

Representative terminal output from `python tests/attack_simulator.py`. Verdict and detail strings are reproduced in format; host addresses and timestamps vary per run. The matching `evidence_report.json` carries the same values as structured records.

```text
==============================================================================
  PG-SHIELD AUTOMATED BEFORE-VS-AFTER SECURITY VERIFICATION
==============================================================================

--- BEFORE (db-insecure:5433) ---
  1. Plaintext Transport : [VULNERABLE] Plaintext connection accepted (no TLS)
  2. Cross-Tenant IDOR   : [VULNERABLE] Leaked 3 hospital_b patient rows across tenants
  3. Insider Raw PII     : [VULNERABLE] Raw PII exposed: aarav.demo@example.test / 9876543210 / DEMO-ID-1001
  4. Brute-Force Defense : [VULNERABLE] Account still active after 4 failed attempts
  5. Destructive DDL     : [VULNERABLE] CRITICAL: Table patient_records DROPPED by app role!

--- AFTER  (db-hardened:5434) ---
  1. Plaintext Transport : [PROTECTED ] Plaintext rejected (connection to server at "127.0.0.1", port 5434 failed: FATAL:  no pg_hba.conf entry for host "127.0.0.1", user "app_tenant_a", database "medvault", no encryption)
  2. Cross-Tenant IDOR   : [PROTECTED ] 0 hospital_b rows visible (RLS enforced)
  3. Insider Raw PII     : [PROTECTED ] Raw table denied; masked view: aa***@example.test / XXXXXX3210
  4. Brute-Force Defense : [PROTECTED ] Account auto-locked by DAM Sentinel (connection to server at "127.0.0.1", port 5434 failed: FATAL:  role "analyst_role" is not permitted to log in)
  5. Destructive DDL     : [PROTECTED ] DROP denied + DAM containment triggered (connection to server at "127.0.0.1", port 5434 failed: FATAL:  must be owner of table patient_records)

Saved structured test evidence to: evidence_report.json
==============================================================================
```

Sentinel console excerpt from the same run:

```json
[PG-SHIELD ALERT] {"timestamp":"2026-01-01T00:00:00+00:00","severity":"HIGH","alert_type":"PLAINTEXT_CONNECTION_REJECTED","role":"app_tenant_a","detail":"no pg_hba.conf entry for host \"127.0.0.1\", user \"app_tenant_a\", database \"medvault\", no encryption","action":"REJECTED_BY_TLS_POLICY"}
[PG-SHIELD ALERT] {"timestamp":"2026-01-01T00:00:00+00:00","severity":"HIGH","alert_type":"UNAUTHORIZED_ACCESS_ATTEMPT","role":"analyst_role","detail":"permission denied for table patient_records","action":"BLOCKED_BY_RBAC_AND_LOGGED"}
[PG-SHIELD ALERT] {"timestamp":"2026-01-01T00:00:00+00:00","severity":"CRITICAL","alert_type":"BRUTE_FORCE_DETECTED","role":"analyst_role","detail":"password authentication failed for user \"analyst_role\"","action":"LOCKED:analyst_role"}
[PG-SHIELD ALERT] {"timestamp":"2026-01-01T00:00:00+00:00","severity":"CRITICAL","alert_type":"DESTRUCTIVE_DDL_ATTEMPT","role":"app_tenant_a","detail":"must be owner of table patient_records","action":"LOCKED:app_tenant_a"}
```

## Appendix B — Repository File Tree

```text
PG-Shield/
├── .env.example                 # Environment template (placeholders, no real secrets)
├── .gitignore                   # Excludes .env, .env.*, backups, *.sql.enc, *.sha256
├── docker-compose.yml           # 4 services, 2 volumes, bridge network
├── Makefile                     # up | down | ps | logs | test | backup | reset | clean
├── README.md
├── db/
│   ├── Dockerfile.pg            # postgres:16-alpine + openssl
│   ├── entrypoint_hardened.sh   # cert generation, ownership and permission fixes
│   ├── 02_hba.sh                # hostssl + scram-sha-256, hostnossl reject
│   ├── init_insecure.sql        # baseline: plaintext PII, ALL PRIVILEGES, owner role
│   └── 01_init_hardened.sql     # pgcrypto, RLS, masked view, RBAC, containment, ledger
├── sentinel/
│   ├── Dockerfile               # non-root Python 3.12
│   ├── requirements.txt
│   └── dam_sentinel.py          # CSV tail, 4 rules, JSONL alerts, lockout call
├── dashboard/
│   ├── Dockerfile               # non-root FastAPI/uvicorn
│   ├── requirements.txt
│   ├── app.py                   # health, run-suite, inspect-data, incidents, reset-demo
│   └── static/index.html        # offline single-page console
├── tests/
│   ├── requirements.txt
│   └── attack_simulator.py      # 5 checks x 2 targets, evidence_report.json
├── scripts/
│   ├── encrypted_backup.sh      # pg_dump | openssl aes-256-cbc | sha256 | restore test
│   └── reset_demo.sh            # POST /api/reset-demo wrapper
└── docs/
    ├── DEMO_RUNBOOK.md          # evidence checklist and viva notes
    └── assessment_screenshots/  # 01..10 (see Appendix C)
```

## Appendix C — Screenshot Index

| Figure | File | Shows | Used in |
|---|---|---|---|
| 1 | `05-database-status-cards.png` | Both instances ONLINE after bring-up | §5.1 |
| 2 | `01-dashboard-overview.png` | Full console: status, masked rows, alerts | §5.6 |
| 3 | `02-before-after-results.png` | 5/5 VULNERABLE vs 5/5 PROTECTED | §6.2 |
| 4 | `09-five-check-results-matrix.png` | Per-test verdict matrix | §6.2 |
| 5 | `07-tenant-a-rows.png` | Three `hospital_a` rows only | §6.3 |
| 6 | `06-masked-analyst-view.png` | Masked analyst projection | §6.3 |
| 7 | `08-encrypted-storage-tab.png` | Ciphertext previews | §6.3 |
| 8 | `10-sentinel-alerts-panel.png` | Live alert panel | §6.3 |
| 9 | `03-tenant-isolation-and-alerts.png` | Isolation tab with alert context | Appendix C |
| 10 | `04-encrypted-storage.png` | Alternate encrypted-storage capture | Appendix C |

*All files are in `docs/assessment_screenshots/` within the project directory.*

![Figure 9](docs/assessment_screenshots/03-tenant-isolation-and-alerts.png)

*Figure 9. Tenant-isolation tab captured with the alert panel, showing the row filter and the monitoring output in one view.*

![Figure 10](docs/assessment_screenshots/04-encrypted-storage.png)

*Figure 10. Additional encrypted-storage capture, retained as a cross-check on Figure 7.*

<!-- body word count: 4490. Measured with `wc -w` on everything before "## Appendix A", so Appendices A–C are excluded. Abstract = 170 words. -->
