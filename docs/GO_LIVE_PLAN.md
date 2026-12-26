# CrowdStorage go-live plan

> **Doc 15** · [Document index](./DOCUMENT_INDEX.md)

**Repo release:** v0.7 · **Audience:** CEO, SRE, Platform, Legal, Finance, Demand, QA  
**Purpose:** Single checklist and sequence to move from **staging** to **design partner** to **controlled production** without skipping trust, billing, or durability gates.

**Related:** Doc **00** [DOCUMENT_INDEX.md](./DOCUMENT_INDEX.md) · [BACKLOG.md](./BACKLOG.md) (task IDs) · [PRODUCTION_TOPOLOGY.md](./PRODUCTION_TOPOLOGY.md) · [SERVER_DEPLOYMENT.md](./SERVER_DEPLOYMENT.md) · [TEST_PLAN.md](./TEST_PLAN.md) · [CEO_STRATEGY.md](./CEO_STRATEGY.md) §3

---

## 1. Launch phases (what “go live” means)

| Phase | Name | Customer data | Host payouts | Public marketing |
|-------|------|---------------|--------------|------------------|
| **0** | Staging | Synthetic only | Sandbox / off | Internal |
| **1** | Design partner | **One** signed customer; counsel-approved agreements; limited pilot data that is not the sole copy of critical data | Connect sandbox or manual pilot | Named partner only |
| **2** | Beachhead GA | Paying customers in **one** region/vertical | Live Connect + KYC | Narrow ICP only |
| **3** | Scale | Expand region/SKU after supply KPIs | Full pool + caps | Per CEO strategy |

**Rule:** Do not enter **Phase 1** until **Phase 0 exit**, **P0 legal gates**, buyer validation (**GTM-008**), and beachhead selection (**GTM-001**) are complete. Agree on the pilot workload, data classification, restore criteria, and success measures before ingest. Do not use CrowdStorage as the sole copy of irreplaceable or production-critical data during the pilot. Do not enter **Phase 2** until **Phase 1** restore/SLO evidence, the first invoice (**PAY-004**), and a credible unit-economics case are documented.

```mermaid
flowchart LR
  P0[Phase 0 Staging]
  G1[P0 gates Legal Ops]
  P1[Phase 1 Design partner]
  G2[P1 gates QA SLO invoice]
  P2[Phase 2 Beachhead GA]
  P0 --> G1 --> P1 --> G2 --> P2
```

---

## 2. Hard gates (must pass)

Track owners and dates in your run tracker; map items to [BACKLOG.md](./BACKLOG.md).

### 2.1 Legal & trust (blocks real payloads)

| ✓ | ID | Requirement | Owner | Evidence |
|---|-----|-------------|-------|----------|
| ☐ | LEG-001 | Counsel-signed **ToS, Privacy, Host Agreement, Customer Agreement** (`docs/legal/`) | Legal | Signed PDFs + version IDs published |
| ☐ | LEG-002 | **Cyber liability** insurance bound | Legal + Finance | Certificate / policy summary |
| ✅ | ENG-001 | **Click-wrap audit** (`terms_acceptance_audit`, customer/agent onboard) | Platform | Sample export via admin terms API |
| ☐ | — | In-app links to **final** legal docs on onboard + host install | Demand + Legal | Screenshots / URLs on prod |

### 2.2 Payments (blocks charging & host withdrawals)

| ✓ | ID | Requirement | Owner | Evidence |
|---|-----|-------------|-------|----------|
| ☐ | PAY-001 | **Stripe Billing** live: API key + webhook secret + `stripe` package | Finance + Platform | `GET /api/v1/billing/status` → `mode: live`; test invoice paid in Stripe test then prod |
| ☐ | PAY-002 | **Stripe Connect** host onboarding tested | Finance + Supply | Sandbox host completes `/agents/me/payout/connect-link` |
| ☐ | PAY-003 | **Disputes** runbook + webhook monitored | Finance | Playbook doc + `billing_disputes` row on test dispute |
| ☐ | PAY-004 | **First customer invoice** end-to-end | Finance + Demand | Paid invoice + usage period matches `usage_records` |
| ☐ | ENG-003 | Production **KYC provider** (not stub-only in prod) | Platform + Finance | Provider case ID on qualified host |

### 2.3 Platform & security (blocks production `APP_ENV=production`)

| ✓ | ID | Requirement | Owner | Evidence |
|---|-----|-------------|-------|----------|
| ☐ | OPS-001 | Deploy per [PRODUCTION_TOPOLOGY.md](./PRODUCTION_TOPOLOGY.md) | SRE | Postgres + external blobs + KMS; boot without SQLite/local blob |
| ☐ | — | `SECRET_KEY` / KMS not dev defaults; secrets in vault | SRE + Security | Secret manager audit |
| ☐ | — | Admin: **X-Admin-Key** + IP allowlist and/or **OIDC**; bootstrap disabled | Security | Negative test from public IP |
| ☐ | — | TLS everywhere; optional **agent mTLS** per [API_GATEWAY.md](./API_GATEWAY.md) | SRE | Cert expiry monitoring |
| ☐ | — | `ENABLE_OPENAPI=false`, self-registration policy decided | CEO + Platform | Env screenshot / config as code |
| ◐ | ENG-006 | **Email verification** via ESP (not log-only) if `EMAIL_VERIFICATION_REQUIRED=true` | Platform | Delivered email + verify flow |

### 2.4 GTM (blocks external promise)

| ✓ | ID | Requirement | Owner | Evidence |
|---|-----|-------------|-------|----------|
| ☐ | GTM-008 | **Buyer discovery** in no more than two candidate segments before selecting the beachhead | CEO + Demand | Interview notes, recurring customer problem, restore/procurement requirements, and credible pilot interest |
| ☐ | GTM-001 | **Beachhead** chosen; `BEACHHEAD_REGION` set | CEO + PM | One-pager in [CEO_STRATEGY.md](./CEO_STRATEGY.md) §2 |
| ☐ | GTM-002 | **Design partner** MSA + security review | CEO + Demand | Signed order + contact tree |
| ☐ | QA-001 | [TEST_PLAN.md](./TEST_PLAN.md) **design partner sign-off** | QA | M-01–M-10 + installer smoke signed |

---

## 3. Phase 0 exit — staging ready

Complete **before** pointing any design partner at the environment.

### 3.1 Infrastructure

| Step | Action | Doc |
|------|--------|-----|
| 1 | Provision managed **PostgreSQL**, run `alembic upgrade head` | [SERVER_DEPLOYMENT.md](./SERVER_DEPLOYMENT.md) |
| 2 | Provision **object storage** (S3/GCS/Azure); set `BLOB_BACKEND` | [PRODUCTION_TOPOLOGY.md](./PRODUCTION_TOPOLOGY.md) |
| 3 | Configure **KMS** for DEK wrap (`KMS_PROVIDER`) | [CEO_IMPLEMENTATION.md](./CEO_IMPLEMENTATION.md) |
| 4 | Deploy API behind HTTPS load balancer; health checks on `/health` | [SERVER_DEPLOYMENT.md](./SERVER_DEPLOYMENT.md) |
| 5 | Enable **OTEL** + scrape **Prometheus** `/admin/metrics/prometheus` | [PRODUCTION_TOPOLOGY.md](./PRODUCTION_TOPOLOGY.md) |
| 6 | Run **rebuild worker** (`REBUILD_WORKER_ENABLED=true`) or scheduled `process-rebuild` | [AGENT_INSTALL.md](./AGENT_INSTALL.md) |

### 3.2 Configuration checklist (production-shaped staging)

```env
APP_ENV=production
DATABASE_URL=postgresql+psycopg2://...
USE_ALEMBIC_MIGRATIONS=true
BLOB_BACKEND=s3
KMS_PROVIDER=aws
SECRET_KEY=<from-secret-manager>
ADMIN_API_KEY=<from-secret-manager>
ADMIN_IP_ALLOWLIST=<office-or-vpn-cidrs>
ENABLE_CUSTOMER_BOOTSTRAP=false
ENABLE_CUSTOMER_SELF_REGISTRATION=false
DESIGN_PARTNER_MODE=true
BEACHHEAD_REGION=<chosen>
STRIPE_API_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
OTEL_ENABLED=true
REBUILD_WORKER_ENABLED=true
```

### 3.3 Staging validation

| Check | Command / URL |
|-------|----------------|
| CI | `pytest -q tests/` (19 tests) |
| Manual matrix | [TEST_PLAN.md](./TEST_PLAN.md) M-01–M-08 |
| Durability drill | M-06 rebuild; confirm backlog drains |
| Cron | `scripts/ops-cron.sh stale-sweep`, `vest-month` against staging API |

**Phase 0 exit sign-off:** Platform lead + SRE (infra) + QA (matrix).

---

## 4. Phase 1 — design partner go-live

### 4.1 Provision partner

| Step | Action |
|------|--------|
| 1 | Legal: customer agreement + DPA if required |
| 2 | Create customer (API or controlled onboard); deliver **API key** out-of-band |
| 3 | Create initial bucket(s); document pilot data scope, restore criteria, tier, and SLA in writing |
| 4 | Optional: fleet enrollment tokens for partner IoT ([DASHBOARDS.md](./DASHBOARDS.md)) |
| 5 | Finance: Stripe customer + payment method; agree billing calendar |

### 4.2 Supply for partner region

| Step | Action |
|------|--------|
| 1 | Onboard **minimum replica pool** (≥3 qualified hosts, distinct regions per placement rules) |
| 2 | Hosts use [AGENT_INSTALL.md](./AGENT_INSTALL.md) packages; not git+pip for production hosts |
| 3 | Monitor proof pass rate and rebuild median on `/leadership` |

### 4.3 Partner cutover day (runbook)

| Time | Task | Owner |
|------|------|-------|
| T-7d | Freeze staging build tag; QA sign-off | QA |
| T-1d | Confirm cron + on-call rotation | SRE |
| T-0 | Deploy tagged release; prod smoke §6 [TEST_PLAN.md](./TEST_PLAN.md) | SRE |
| T-0 | Partner smoke: PUT/GET + SLA dashboard | CS + QA |
| T+1d | Review metrics: proof %, rebuild queue, errors | Platform |
| T+7d | Executive readout: incidents, bytes stored, invoice preview | CEO |

### 4.4 Rollback

| Trigger | Action |
|---------|--------|
| Sev-1 durability or security | Stop new ingest (feature flag / comms); preserve metadata; CEO + Legal |
| Bad deploy | Redeploy previous image/tag; DB forward-only unless migration rollback doc exists |
| Billing mis-invoice | Void Stripe draft; fix usage; re-issue per Finance playbook |

**Phase 1 exit:** Partner reference call + **PAY-004** + **OPS-002** rebuild SLO exercised at least once under real churn.

---

## 5. Phase 2 — beachhead general availability

Proceed only when Phase 1 stable **≥30 days** (adjust per CEO).

| ✓ | ID | KPI | Target |
|---|-----|-----|--------|
| ☐ | GTM-003 | Qualified host capacity | Sized to validated demand; expand only after recovery, retention, and margin evidence |
| ☐ | GTM-004 | Proof pass rate | &gt;70% |
| ☐ | GTM-006 | Customer unavailability events | &lt;5% / month |
| ☐ | GTM-007 | Gross margin on storage line | Positive (Finance model + live revenue) |

Enable broader **self-registration** only if Legal and abuse process approve (`ENABLE_CUSTOMER_SELF_REGISTRATION`).

Optional before scale: **ENG-005** SSO, **PERF-002** Redis, **LEG-003** SOC 2 — not required for Phase 2 if design partner risk accepted in writing.

---

## 6. Operations after go-live

### 6.1 Cron / jobs

| Job | Suggested schedule | Endpoint / CLI |
|-----|-------------------|----------------|
| Stale agent sweep | Every 15 min | `POST /api/v1/agents/internal/stale-sweep` |
| Monthly vesting | 1st of month | `POST /api/v1/admin/ledger/vest-month` |
| Heartbeat prune | Weekly | `python -m app.cli prune-heartbeats` |
| Rebuild processing | Continuous worker or every 2–5 min | `REBUILD_WORKER_ENABLED` or admin rebuild |
| Invoice generation | Monthly per Finance | `POST /api/v1/billing/admin/customers/{id}/invoice-draft` |

Use `scripts/ops-cron.sh` with `BASE_URL` and admin credentials.

### 6.2 Dashboards & alerts (minimum)

| Signal | Source | Alert if |
|--------|--------|----------|
| API up | `/health` | Non-200 &gt;2 min |
| Rebuild backlog age | `/admin/metrics` / Prometheus | Median &gt;24h SLO |
| Proof failure rate | `/admin/metrics` | &lt;70% weekly |
| Heartbeats/min | Prometheus | Drop &gt;50% vs baseline |
| Stripe webhooks | Stripe dashboard + `stripe_webhook_events` | Failed status rows |
| Disputes | `/api/v1/billing/admin/disputes` | New `needs_response` |

### 6.3 Incident comms

| Severity | Notify | Customer comms |
|----------|--------|----------------|
| Sev-1 | Platform on-call, Security, CEO | CS within 1h template (Legal review) |
| Sev-2 | SRE + Platform lead | CS if SLA at risk |
| Sev-3/4 | Engineering queue | As needed |

See [TEST_PLAN.md](./TEST_PLAN.md) §8 for severity definitions.

---

## 7. RACI — go-live decision

| Decision | Accountable | Responsible | Consulted | Informed |
|----------|-------------|-------------|-----------|----------|
| Phase 0 → 1 (partner data) | CEO | SRE + Platform | Legal, Security, QA | All-hands |
| Enable live billing | CEO | Finance | Demand, Platform | Board |
| Host payouts live | CEO | Finance | Supply, Legal | Hosts |
| Phase 1 → 2 (GA) | CEO | PM + Demand | Finance, SRE | Company |

---

## 8. Go / no-go meeting agenda (30 min)

1. **Gates:** LEG-001/002, OPS-001, PAY-001, QA-001 status (red/yellow/green)  
2. **Build:** `/health` version, migration head, open Sev-1/2 bugs  
3. **Durability:** Rebuild median, proof %, active replicas for partner buckets  
4. **Commercial:** Partner sign-off, invoice path, support contacts  
5. **Rollback:** Named owner and last green deploy tag  
6. **Decision:** Go / delay with dated re-check  

---

## 9. Document maintenance

| When | Update |
|------|--------|
| Beachhead chosen | §2.4, `BEACHHEAD_REGION`, [EMPLOYEE_GUIDE.md](./EMPLOYEE_GUIDE.md) |
| New billing/KYC provider | §2.2, [IMPLEMENTATION_ROADMAP.md](./IMPLEMENTATION_ROADMAP.md) |
| Post-mortem after launch | §6 alerts + [BACKLOG.md](./BACKLOG.md) |

**Maintainer:** Chief of staff or SRE lead.

---

## 10. Revision log

| Date | Version | Change |
|------|---------|--------|
| 2026-12-26 | 1.0 | Initial go-live plan aligned to v0.7 backlog and topology |

---

*CrowdStorage — internal use. Legal must approve external commitments.*