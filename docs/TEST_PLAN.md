# CrowdStorage test plan

> **Doc 14** · [Document index](./DOCUMENT_INDEX.md)

**Repo version:** 0.7.0 (`GET /health` → `version`)  
**Audience:** QA, Platform, SRE, release managers

---

## 1. Objectives

- Prove **regression safety** before merges (CI).  
- Prove **release readiness** on staging before design partners.  
- Provide **evidence** for durability/SLA claims (rebuild, proof, ingest)—without using production customer PII in tickets.

---

## 2. Test environments

| Env | Purpose | Data |
|-----|---------|------|
| **Local dev** | Engineer + QA exploratory | SQLite, synthetic emails, `ADMIN_API_KEY=dev-admin` |
| **CI** | PR gate | Same as dev; `REBUILD_WORKER_ENABLED=false`, `APP_ENV=development` |
| **Staging** | Pre-release + partner smoke | Postgres + blob backend per [SERVER_DEPLOYMENT.md](./SERVER_DEPLOYMENT.md) |
| **Production** | Limited smoke only | No destructive admin tests; read-only checks where possible |

**Setup (local/CI):**

```powershell
.\scripts\setup.ps1
$env:ADMIN_API_KEY="dev-admin"
$env:REBUILD_WORKER_ENABLED="false"
$env:APP_ENV="development"
cd server
.\.venv\Scripts\python.exe -m pytest -q tests/
```

---

## 3. Automated tests (CI)

**Workflow:** `.github/workflows/ci.yml`  
**Suite:** `server/tests/`

| Module | Coverage |
|--------|----------|
| `test_api.py` | Health, agent register, admin auth, metrics, customer bootstrap/SLA, DEK crypto roundtrip, rebuild scan |
| `test_onboard.py` | Customer onboard, fleet enrollment token, agent fleet enroll, fleet device list |
| `test_ingest.py` | Bucket create, PUT object, placement E2E |
| `test_revenue.py` | Revenue-linked pool settlement with qualified hosts |
| `test_billing.py` | Invoice draft, webhook idempotency, disputes |
| `test_customer_security.py` | API key rotation, email verification hooks, KYC stub, Connect stub |

**Pass criteria:** `pytest -q tests/` exits 0 on `main` and release branches (19 tests).

**When to add tests:** Any P0/P1 change in [BACKLOG.md](./BACKLOG.md) (new API, billing, fleet, security).

---

## 4. Manual / staging — release matrix

Run before **design partner** or **production** promote. Record build: `/health` JSON (`version`, `app_env`).

| ID | Scenario | Steps | Expected | Owner |
|----|----------|-------|----------|-------|
| M-01 | Customer onboard | Open `/onboard/customer` → complete wizard → land on `/app/company` | API key shown once; bucket exists if requested | QA |
| M-02 | Company storage | Create bucket → PUT/GET object via API or UI | Round-trip bytes match; SLA dashboard updates | QA |
| M-03 | Fleet token | Company console → create enrollment token | Token single-use semantics; label stored | QA |
| M-04 | Host enroll | `/app/host` or agent with token → `POST .../fleet/enroll` | Device appears in company fleet table | QA |
| M-05 | Agent earn path | Install agent ([AGENT_INSTALL.md](./AGENT_INSTALL.md)) → heartbeats | Wallet/score visible; proof challenge on heartbeat (staging) | QA + Supply |
| M-06 | Rebuild | Take agent offline with replicas → run rebuild worker / cron | Replica count recovers; backlog drains | Platform + SRE |
| M-07 | Admin metrics | `/app/platform` or `GET /api/v1/admin/metrics` with admin key | Prometheus + leadership numbers sane | SRE |
| M-08 | Security | Verify bootstrap disabled (`APP_ENV=production`), admin without key → 401/403 | Matches [PRODUCTION_TOPOLOGY.md](./PRODUCTION_TOPOLOGY.md) | Security |
| M-09 | Billing stub | `POST` Stripe webhook test payload (if configured) | No crash; idempotent handling | Demand + QA |
| M-10 | Browsers | Chrome + Edge on dashboards; one mobile viewport | No blocking JS errors on core flows | QA UAT |

**Browsers (minimum):** Latest Chrome/Edge; Safari if Mac available for host onboarding demos.

---

## 5. Agent / installer smoke

| Platform | Check |
|----------|--------|
| Windows | `scripts/packaging/` or documented install → agent registers → heartbeat |
| Linux `.deb` | Same |
| Raspberry Pi | Cloud-init or manual per packaging README (staging only) |

Failures → ticket with OS version, agent logs (redact tokens), server `agent_id`.

---

## 6. Production smoke (post-deploy)

| Check | Command / URL | Owner |
|-------|----------------|-------|
| Liveness | `GET /health` → 200 | SRE |
| Version tag | `version` matches release | SRE |
| Cron | `ops-cron` vest-month / stale-sweep with admin auth | SRE |
| Alerting | OTEL/Prometheus receiving heartbeats | SRE |

**Do not** run suspend/wipe/content tests against prod customer agents without CEO + Legal approval.

---

## 7. Sign-off checklist

| Gate | Required evidence |
|------|-------------------|
| **Merge to main** | CI green |
| **Staging promote** | M-01–M-08 pass; known failures documented |
| **Design partner** | M-01–M-10 + installer smoke; Legal confirms agreements live |
| **Production** | §6 smoke + rollback plan |

**Sign-off roles:** QA (matrix), Platform lead (durability M-06), SRE (§6), CEO (partner gate).

---

## 8. Defect severity (routing)

| Sev | Definition | Example | Notify |
|-----|------------|---------|--------|
| 1 | Data loss, key leak, full outage | Plaintext blob, admin exposed | Platform on-call + Security + CEO |
| 2 | SLA breach risk, rebuild stuck | Queue age &gt; SLO | SRE + CS |
| 3 | Feature broken, workaround exists | UI enroll fails, API works | QA → engineering |
| 4 | Cosmetic / docs | Copy, layout | Backlog |

---

## 9. Backlog test gaps (track in [BACKLOG.md](./BACKLOG.md))

| Feature | Automated | Manual |
|---------|-----------|--------|
| Live Stripe billing | ☐ | M-09 expanded |
| KYC provider | ☐ | Payout sandbox |
| Click-wrap audit API | ☐ | Legal review export |
| Mobile fleet enroll | ☐ | Parity with M-04 |
| SSO company console | ☐ | IdP test tenant |

---

## 10. Revision log

| Date | Change |
|------|--------|
| 2026-12-26 | Initial plan (v0.6); aligns with [EMPLOYEE_GUIDE.md](./EMPLOYEE_GUIDE.md) §4.19 |

**Maintainer:** QA lead (or Platform until hired).