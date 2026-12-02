---
title: PG-Shield PBL Assignment 2 Report
tags:
  - PBL
  - database-security
  - draft
status: student-completion-draft
---

# PG-Shield
## A local demonstration of safer database access

**Course:** CSSF4017P - OS, Application & Cloud Security, Semester VII  
**Main track:** Track C - Unit III: Database Security (CO3)  
**Related track:** Track D - Unit IV: Application Security (CO4)

| Student details | Fill in before submission |
|---|---|
| Student name(s) | |
| SAP ID(s) | |
| Batch | |
| Submission date | |

> [!warning] Working draft - not ready to submit
> This note follows the report headings in the supplied student sheet and includes evidence from the local project. Add your own explanations, verify the claims, and complete the highlighted prompts, personal details, reflections, and contribution table. The report target is **3,000-4,500 words** (appendices excluded). This draft is shorter than that target. The assignment limits AI-generated material to **20%** unless the LMS says otherwise.

The local dashboard address used for testing was `http://localhost:8080`. It is only useful on the computer running the lab; it is not a public deployment link.

## Assessment guide

The student sheet asks for **two submissions**:

1. A presentation of **10-12 slides**.
2. One project report of **3,000-4,500 words**, in PDF or Word format.

The project must include hands-on work and evidence. The report should use the headings below in order, explain the work in the student's own words, and include readable screenshots. Add every team member's name and SAP ID, about 150 words of reflection from each member, a contribution statement, and a truthful AI-tool disclosure. Submit the report and slides through the LMS.

Suggested word plan:

| Part | Suggested length |
|---|---:|
| Abstract | 150-200 words |
| Sections 1-3: problem, scope and course background | 800-1,000 combined |
| Sections 4-6: design, implementation, tests and results | 1,500-1,900 combined |
| Sections 7-8: security analysis and limits | 500-700 combined |
| Section 9: reflection | About 150 words per team member |
| Total | Keep within 3,000-4,500 words; adjust for team size |

### Slide outline required by the sheet

1. Title and team
2. Problem and context
3. Objectives and scope
4. Course concepts applied
5. Design, architecture or risk review
6. Implementation
7. Demonstration, results and evidence
8. Security analysis
9. Limitations and recommendations
10. Reflection and key learnings
11. AI-tool disclosure and references

## Abstract

PG-Shield is a local learning project that compares a deliberately weak PostgreSQL setup with a more carefully restricted setup. It focuses on a practical problem: one database login or a mistake in an application can expose records belonging to other customers. The project runs two PostgreSQL databases in Docker, uses fictional patient records, and provides a small web page for demonstrations. The safer database requires encrypted network connections, limits what application and analyst accounts can do, restricts tenant records, masks selected fields in an analyst view, and records suspicious activity for a small monitoring service. Tests were run against both databases for unencrypted access, cross-tenant reading, access to raw personal fields, repeated failed logins, and an attempt to remove a table. The dashboard showed the expected contrast in all five checks. A separate backup exercise verified a checksum and restored six sample rows. The lab is for local teaching only: it uses demonstration credentials and data, and its deliberately weak database must not be exposed to a public network. The final student version should explain the design decisions and evidence in the student's own words.

> [!note] Student check
> Confirm this describes what you built and tested. Rewrite it in your own words and keep the abstract between 150 and 200 words.

## 1. Introduction and Problem Statement

Many applications use a database account to read and change records. If that account has broad access, a mistake in the application or a stolen password can expose more information than the user should see. This project demonstrates that some protections can be placed in the database itself, rather than relying only on application code.

PG-Shield compares a baseline database with a restricted database using the same fictional records and a local dashboard. The people represented in the sample are not real. The project is intended to show the difference between broad access and controls such as tenant-specific access, masked views, encrypted connections and activity alerts.

**Write in your own words:** Describe a realistic situation where a staff member or customer could see another organization's information. Explain who would be affected, why it matters, and how database checks help. Add sources you consulted. Suggested length: 300-400 words.

## 2. Scope, Objectives and Ethical Boundaries

**Included:** a local PostgreSQL comparison, a dashboard, an activity-monitoring service, five controlled security checks, sample-data inspection, and an encrypted backup-and-restore check.

**Not included:** testing a real hospital or company, using real patient records, placing the intentionally weak database online, or claiming the lab is ready for production.

**Objectives:** check whether an unencrypted connection is accepted; whether one organization can read another's rows; whether an analyst can read raw personal fields; whether repeated wrong passwords lead to an alert and account lock; and whether an application account can remove a table. The backup exercise checks whether the archive can be verified and restored.

The checks were made against the project's own containers. The records use fictional names and reserved `.test` email addresses. The project contains demonstration passwords and a sample encryption key; these are for the isolated lab only and must not be reused.

**Important network note:** the current Compose file maps database ports to the host without an explicit `127.0.0.1` binding. Depending on the computer's network setup, those ports may be reachable from other devices. Keep this lab on a trusted isolated network, and restrict the host bindings before describing it as local-only on a shared network. Never publish the deliberately weak database.

**Student check:** Confirm which safeguards you personally used, how the lab was isolated, and whether you changed the port bindings. Suggested length: 200-300 words.

## 3. Background

The main course connection is **Unit III: Database Security (CO3)**, listed as Track C in the student sheet. The project applies account permissions, encrypted database connections, limits on which records a user can see, masking, and database activity logging.

It also relates to **Unit IV: Application Security (CO4)**. The dashboard uses database accounts and demonstrates how the database can limit damage if an application account is misused.

**Student writing prompt:** Name the exact topics taught in class. Explain at least three course ideas in your own words and connect each one to a project setting or test. Suggested length: 250-350 words.

## 4. Design and Methodology

The lab is started with Docker Compose. The dashboard sends checks to both databases. The monitoring service reads the hardened database's activity log and can request an account lock when it finds a rule-breaking event. A separate incident table records containment actions.

### Simple project flow

```text
Student browser
      |
      v
Dashboard --------> Baseline PostgreSQL
      |
      +------------> Hardened PostgreSQL
                            |
                            v
                    Monitoring service
                    reads activity log
```

All parts are intended to run in the lab. The deliberately weak database is for comparison only and is not a deployment target.

### Tools and their purpose

| Tool | How it is used |
|---|---|
| PostgreSQL 16 | Runs both databases and stores the fictional records. |
| Docker Compose | Starts the databases, dashboard and monitoring service together. |
| FastAPI and Python | Connect the dashboard to the databases and show test results. |
| Database access rules | Limit account permissions, tenant records, visible fields and network access. |
| OpenSSL and shell scripts | Create and check the encrypted backup, then test a restore. |

### Simple risk review

| Risk | Project response | What still needs attention |
|---|---|---|
| One organization reads another's records | The database checks the account's organization before returning rows. | Review every table and every access route in a real system. |
| An analyst sees sensitive fields | Raw-table access is denied; a view hides parts of selected fields. | Masking does not replace limits on who can see diagnoses. |
| Repeated wrong passwords | Monitoring raises an alert and locks a demonstration account. | Tune lockout rules carefully to avoid locking out the wrong person. |
| A backup is exposed | The exercise encrypts the archive and checks its file checksum. | Keep recovery keys separate and test recovery regularly. |

**Student writing prompt:** Explain why you chose the tools, how information moves through the system, and which risk matters most. Suggested length for the full section: 450-600 words.

## 5. Implementation

The project has four services: a weak comparison database, a hardened database, a monitoring service and a dashboard. The hardened database uses a separate setup file for account permissions, tenant limits and the masked analyst view. Its connection rules reject unencrypted network connections. The monitoring program reads database activity logs and asks the database to lock selected accounts when its rules match.

### Run and inspect the lab

1. From the project folder, start it with:

   ```sh
   docker compose up -d --build
   ```

2. Check the four services:

   ```sh
   docker compose ps
   ```

   Both database services should report healthy before using the dashboard.

3. Open `http://localhost:8080` and confirm both databases are online.
4. Use **Run 5-Attack Comparison** to run the five checks.
5. Read the results and the alert entries. Use the data tabs to see masked values, tenant-limited rows and encrypted-value previews.
6. Use **Reset Demo State** after a test locks an account or removes the weak comparison table.

Project files to explain include `docker-compose.yml` (services and ports), `db/01_init_hardened.sql` (database rules), `db/02_hba.sh` (connection rules), `dashboard/app.py` (test and inspection requests), and `sentinel/dam_sentinel.py` (activity monitoring). Describe only settings you have read and can explain.

**Figure 1.** Dashboard overview from the running project. The records are fictional demo data.

![[assets/01-dashboard-overview.png|1100]]

**Figure 2.** Database status, containment count and alert count at the time of capture.

![[assets/05-database-status-cards.png|1100]]

**Figure 3.** Analyst view: names, emails and phone numbers are partly hidden.

![[assets/06-masked-analyst-view.png|800]]

**Student writing prompt:** Add the steps you personally followed, identify any setup problem, and explain how you fixed it. Suggested length: 500-700 words.

## 6. Testing and Results

The dashboard comparison was run against the two local databases. These were the observed results:

| Check | Baseline result | Hardened result |
|---|---|---|
| Unencrypted connection | Accepted | Rejected by the connection rule |
| Read another organization's rows | Three hospital_b sample rows were returned | No hospital_b rows were returned to the tenant A account |
| Analyst reads raw fields | Raw sample fields were visible | Raw table denied; masked values returned through the view |
| Four incorrect password attempts | Account remained available | Monitoring locked the analyst demonstration account |
| Application account tries to drop a table | The sample table was removed | The request was denied; monitoring recorded it and locked the demo account |

**Figure 4.** Full before-and-after dashboard after the five checks.

![[assets/02-before-after-results.png|1100]]

**Figure 5.** Close-up of the five-check results matrix.

![[assets/09-five-check-results-matrix.png|1100]]

Inspection showed three tenant A rows through the tenant-scoped account and six rows in the analyst view with masked fields. Six encrypted-value previews were present in storage. The backup exercise created an encrypted archive, verified its SHA-256 file checksum, restored it into a test database and reported six patient rows with six encrypted identifiers.

> [!warning] What happened to the baseline table
> The baseline table was intentionally removed by the destructive-change test. The demo reset was then used to restore the baseline sample data and unlock the hardened demo accounts. The project was reset after testing.

**Student writing prompt:** Explain how you ran each check, what you expected, what happened, and whether anything failed or needed a correction. Keep attempted actions separate from actions that were successfully blocked. Suggested length: 450-600 words.

## 7. Security Analysis and Recommendations

The comparison shows that database permissions can limit the damage caused by a broad application login. The tenant account did not receive another organization's rows in the hardened setup. The analyst account could use a view with hidden fields but could not read the raw table. The hardened database rejected an unencrypted network connection and denied the table-removal request. The monitoring service recorded the failed-password and destructive-change events.

These checks are a small demonstration, not a complete security audit. The passwords and encryption key in the project are sample values. The backup script uses a demonstration passphrase. The test connection settings do not confirm that the server certificate belongs to a trusted server. The Compose file also publishes database ports; restrict them before using this lab on a shared or reachable network. The intentionally weak service must never be published. Logs and alerts should be protected from unauthorized reading or changes.

### Recommended next steps

- Keep the weak comparison database inside an isolated lab and restrict host port bindings.
- Replace sample passwords and keys with managed secrets; do not put real secrets in source files or reports.
- Use trusted certificates and verify the database server's identity, not only that a connection is encrypted.
- Review permissions and tenant rules for every table and every operation.
- Test alert thresholds and account recovery to reduce accidental account lockouts.
- Keep backup keys separate from backup files and regularly test recovery.

**Student writing prompt:** Connect each recommendation to evidence or a remaining risk in this project. Suggested length: 350-450 words.

## 8. Limitations and Future Work

This project uses one computer, a small set of fictional records and a fixed set of demonstration checks. It does not measure performance under load, test every database action, or prove that monitoring catches every kind of misuse. The lab uses demonstration secrets and a simple backup process rather than a key-management service. The local dashboard and screenshot evidence are not a public deployment.

Possible future work includes checking server certificates, using a managed key store, testing updates and deletes, improving account recovery, checking for false alarms, and making the test run repeatable. Any further testing should remain limited to systems the student owns or has written permission to assess.

**Student writing prompt:** State what you did not test, why it matters, and which improvement you would do first. Suggested length: 200-300 words.

## 9. Reflection

The assignment asks for about 150 words from each team member. Write about what you personally learned, the hardest part, how you checked your work, what you would change, and how the evidence changed your view of database security. Do not use a reflection written by someone else.

**Member name and SAP ID:** ______________________________

_Write your own reflection here (about 150 words)._

Duplicate this section for each team member. If you worked alone, write one reflection.

## 10. Contribution Statement

Fill in the actual work completed by each person. Make each contribution specific.

| Member and SAP ID | Work completed | Evidence or files |
|---|---|---|
| | | |
| | | |
| | | |

## 11. AI-Tool Disclosure

**Suggested disclosure to review and edit truthfully:**

> I used an AI assistant using Copilot SDK in VS Code to help interpret the assignment sheet, organize this report draft, summarize the project files and test results, and prepare screenshots from the local dashboard. I reviewed the generated material and must replace or revise the marked sections with my own explanation and reflection. I am responsible for checking the final report and keeping AI-generated content within the limit set by the assignment and LMS.

Add any other AI tools actually used, state what each one did, and estimate the AI-written share of the final work. The student sheet sets a maximum of 20% unless the LMS says otherwise. Do not claim that you independently wrote or tested something if you did not.

## References

1. _PBL-based Assignment 2 Student Sheet_, CSSF4017P: OS, Application & Cloud Security, supplied PDF. Used for the required structure, word range, slide outline, ethics rules and AI disclosure requirement.
2. PostgreSQL Global Development Group. [Row Security Policies](https://www.postgresql.org/docs/current/ddl-rowsecurity.html).
3. PostgreSQL Global Development Group. [Secure TCP/IP Connections with SSL](https://www.postgresql.org/docs/current/ssl-tcp.html).
4. Docker. [Compose documentation](https://docs.docker.com/compose/).
5. FastAPI. [FastAPI documentation](https://fastapi.tiangolo.com/).
6. OpenSSL Project. [openssl enc command](https://docs.openssl.org/3.0/man1/openssl-enc/).
7. PG-Shield project files: `README.md`, `docker-compose.yml`, `db/01_init_hardened.sql`, `db/02_hba.sh`, `dashboard/app.py`, `sentinel/dam_sentinel.py`, and `scripts/encrypted_backup.sh`. Add access dates or other details if required by the instructor.

## Appendix A - More project screenshots

**Figure 6.** Tenant A tab showing only the three hospital_a records.

![[assets/07-tenant-a-rows.png|900]]

**Figure 7.** Encrypted storage tab with short previews of encrypted values.

![[assets/08-encrypted-storage-tab.png|900]]

**Figure 8.** Wider dashboard view of the tenant-scoped table and activity alerts.

![[assets/03-tenant-isolation-and-alerts.png|1100]]

**Figure 9.** Wider dashboard view of encrypted storage and activity alerts.

![[assets/04-encrypted-storage.png|1100]]

**Figure 10.** Monitoring panel showing event names, affected accounts and actions.

![[assets/10-sentinel-alerts-panel.png|900]]

All screenshots come from the running local project. The displayed records and identifiers are fictional. Some dashboard counts reflect previous demonstration runs and may change after a reset or another test.

## Final submission checklist

- [ ] Fill in every student's name, SAP ID and batch.
- [ ] Expand the report to 3,000-4,500 words, excluding appendices, using your own explanations.
- [ ] Write an honest reflection of about 150 words for each team member.
- [ ] Complete the contribution statement and AI-tool disclosure.
- [ ] Check that screenshots are readable and contain no real personal data or secrets.
- [ ] Prepare the separate 10-12-slide presentation.
- [ ] Submit both the slides and report through the LMS.
- [ ] Do not use `localhost` as a public deployment link.
- [ ] Rerun the tests yourself before claiming the results as your own work.

> [!note] Local test state
> The latest demonstration run passed the five expected comparison checks. The demo was reset afterward; both databases and the dashboard were online at the time this package was prepared.
