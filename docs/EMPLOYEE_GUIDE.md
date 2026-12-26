# CrowdStorage — employee guide (draft)

> **Doc 03** · [Document index](./DOCUMENT_INDEX.md)

**Audience:** Everyone at the company — from CEO to QA — in one shared reference for **who we are**, **how we work**, **what each role owns**, and **where to find truth** in docs and product.

**Status:** Internal draft. Update after beachhead selection, hiring, and counsel sign-off.  
**Product baseline:** Repository **v0.7 prototype**; use only synthetic data until the [go-live gates](./GO_LIVE_PLAN.md) are satisfied.

**Related:** [PROJECT_IDEA.md](./PROJECT_IDEA.md) (vision), [CEO_STRATEGY.md](./CEO_STRATEGY.md) (strategy & OKRs), [PRICING.md](./PRICING.md) (money), [DASHBOARDS.md](./DASHBOARDS.md) (web apps).

---

## 1. What CrowdStorage is (30 seconds)

We run a **two-sided storage marketplace**:

- **Customers** (businesses) store data via an S3-like API; they pay for GB-months and egress.
- **Hosts** (PCs, Pis, edge/IoT boxes) share disk and uptime; they earn from a **scored, revenue-linked pool** after vesting and proof-of-storage.
- **CrowdStorage** (us) operates the **control plane**: encrypt, replicate, place shards, meter usage, pay hosts, enforce policy, and support both sides.

**We do not** ask hosts to run a datacenter. **We do** ask them to follow clear rules (allocation, uptime, no tampering with ciphertext).

---

## 2. Values and how we work

| Principle | In practice |
|-----------|-------------|
| **Trust before scale** | No production customer payloads until legal and durability gates are met ([CEO_STRATEGY.md](./CEO_STRATEGY.md) §3). |
| **Durability over features** | Rebuild, SLA, proof-of-storage beat new API surface. |
| **One beachhead** | One ICP, one SKU, one region until supply KPIs prove out. |
| **Transparent economics** | Pricing and host payouts must match [PRICING.md](./PRICING.md) and leadership metrics. |
| **Hosts are partners, not “crypto miners”** | Messaging: **monthly bank-style payouts**, clear vesting, support when devices go offline. |

**Default communication:** Decisions that affect customers or hosts are written down (doc PR, runbook, or ticket). Ambiguity goes to **Platform + Legal** before public promise.

---

## 3. Organization map (functions)

Three product **pillars** plus company **enablers**:

```text
                    ┌─────────────┐
                    │    CEO      │
                    │  Board /    │
                    │  Strategy   │
                    └──────┬──────┘
           ┌───────────────┼───────────────┐
           ▼               ▼               ▼
    ┌────────────┐  ┌────────────┐  ┌────────────┐
    │  DEMAND    │  │  PLATFORM  │  │  SUPPLY    │
    │ (customers)│  │ (trust +   │  │ (hosts)    │
    │            │  │  tech core)│  │            │
    └────────────┘  └────────────┘  └────────────┘
           │               │               │
    Sales, CS,       Engineering,     Host success,
    Billing,         SRE, Security    Installers,
    Enterprise       Data/Placement   Partnerships

    Enablers: Legal, Finance, People Ops, Marketing (with CEO/PM)
```

| Function | Owns | Primary metrics |
|----------|------|-----------------|
| **Supply** | Host onboarding, installers, host ToS, payouts support, host NPS | Qualified agents, fill rate, proof pass rate, 7-day retention |
| **Demand** | Customer API, metering, billing narrative, enterprise sales, SLA comms | Paying GB-months, egress, pipeline, churn |
| **Platform** | Placement, encryption, proof, fraud, rebuild, admin security | Rebuild queue depth, margin inputs, incidents |
| **Legal / Compliance** | Agreements, AUP, insurance, SOC2 narrative, law enforcement | Signed policies, audit readiness |
| **Finance** | Unit economics model, invoicing, host pool splits, board reporting | Gross margin, fill rate, churn modeled monthly |
| **QA / Test** | Release quality, regression, prod smoke, test plans per beachhead | Escape rate, CI green, SLA test evidence |

Detailed executive hiring order: [CEO_STRATEGY.md](./CEO_STRATEGY.md) §6.

---

## 4. Role handbook (CEO → testing)

Use this as a **draft RACI**. “A” = accountable, “R” = responsible, “C” = consulted, “I” = informed.

### 4.1 CEO / Co-founder

| | |
|--|--|
| **Mission** | Company outcome: beachhead, capital, key hires, design partners, board narrative. |
| **Accountable for** | Beachhead choice, OKRs, major partnerships, “go / no-go” on prod customer data. |
| **Works closely with** | Legal (trust gate), Finance (unit economics), Demand lead (first revenue), Platform lead (durability story). |
| **Weekly** | Leadership metrics: [CEO_STRATEGY.md](./CEO_STRATEGY.md) §8 — use `/leadership` + `/admin/metrics` when API is up. |
| **Reads** | [PROJECT_IDEA.md](./PROJECT_IDEA.md), [CEO_STRATEGY.md](./CEO_STRATEGY.md), [CEO_PENDING.md](./CEO_PENDING.md). |

---

### 4.2 Chief of staff / Operations (or CEO delegate)

| | |
|--|--|
| **Mission** | Cadence, OKR tracking, cross-functional unblock, vendor contracts (non-eng). |
| **Responsible for** | Weekly metric review ritual, incident comms templates, design partner program logistics. |
| **Tools** | OKR sheet, CRM notes, doc repo (`docs/`), admin cron runbooks ([SERVER_DEPLOYMENT.md](./SERVER_DEPLOYMENT.md)). |

---

### 4.3 General Counsel / Legal (fractional or full-time)

| | |
|--|--|
| **Mission** | Company can **lawfully** hold customer data and pay hosts in target jurisdictions. |
| **Accountable for** | Customer Agreement, Host Agreement, Privacy, ToS, AUP, law-enforcement playbook ([docs/legal/](./legal/)). |
| **Consulted on** | Replication disclosure in UX, content suspend/wipe, KYC/payout rails, regional beachhead. |
| **Gate** | **No real customer payloads** in prod until counsel sign-off + cyber insurance scoped. |
| **Informed by** | Platform (suspend/block APIs), Demand (enterprise MSAs). |

---

### 4.4 VP / Head of Product (beachhead PM)

| | |
|--|--|
| **Mission** | One vertical **won end-to-end**: ICP, SKU, roadmap order, acceptance criteria. |
| **Accountable for** | PRD priorities aligned to [CEO_STRATEGY.md](./CEO_STRATEGY.md) P0–P2; customer + host UX coherence. |
| **Responsible for** | `/onboard/customer`, `/app/company`, `/app/host` flows vs buyer journey; design partner feedback loop. |
| **Consulted by** | Engineering (estimates), Supply (host friction), Demand (sales objections). |
| **Reference** | [DASHBOARDS.md](./DASHBOARDS.md), [PRICING.md](./PRICING.md). |

---

### 4.5 Head of Demand (Sales + Customer success)

| | |
|--|--|
| **Mission** | **Paying customers** in the beachhead vertical; truthful SLA and pricing story. |
| **Responsible for** | Pipeline, design partner contracts, customer onboarding (API keys, buckets), escalation to Platform on outages. |
| **Uses** | `/onboard/customer`, `/app/company`, SLA API, usage estimate endpoints. |
| **Does not** | Promise regions/tiers we do not ship (`SINGLE_PUBLIC_TIER`, host supply phase). |
| **Consults** | Legal (MSA), Finance (invoicing), Platform (incidents). |

---

### 4.6 Account Executive / Sales (IC)

| | |
|--|--|
| **Mission** | Close design partner and expand within vertical. |
| **Responsible for** | Discovery, demo (company console + durability narrative), procurement support. |
| **Demo path** | Customer onboard → bucket → upload → SLA tab; optional IoT fleet story ([DASHBOARDS.md](./DASHBOARDS.md)). |
| **Escalates** | Custom SLAs, data residency, pen test requests → Legal + Platform. |

---

### 4.7 Customer success / Support (Demand)

| | |
|--|--|
| **Mission** | Customers succeed after sale; measurable SLA and restore confidence. |
| **Responsible for** | `/app/company` guidance, ticket triage, relay/egress questions per [PRICING.md](./PRICING.md). |
| **Runs playbooks** | Degraded restore (`restore_status`), rebuild in progress, API key rotation (when product supports). |
| **Escalates** | Data loss suspicion → Platform on-call; abuse → Legal + admin suspend flow. |

---

### 4.8 Head of Supply (Host ecosystem)

| | |
|--|--|
| **Mission** | **Qualified host supply** in one region: installable, measurable, supported. |
| **Accountable for** | Installer quality, host comms, payout FAQ, partner channels (MSP, ISP, universities). |
| **Metrics** | Allocated vs utilized GB, proof pass rate, host 7-day retention ([CEO_STRATEGY.md](./CEO_STRATEGY.md) §8). |
| **Uses** | [AGENT_INSTALL.md](./AGENT_INSTALL.md), `/app/host`, enrollment tokens for fleet customers. |

---

### 4.9 Host support (Supply)

| | |
|--|--|
| **Mission** | Hosts stay online and qualified; earnings questions answered accurately. |
| **Responsible for** | Onboard CLI/mobile/web, vesting/forfeit explanation ([TERMS_OUTLINE.md](./TERMS_OUTLINE.md)), proof failure warnings. |
| **Does not** | Promise instant withdrawal or crypto payouts. |
| **Escalates** | Suspected fraud, policy violations → Platform admin suspend; payout disputes → Finance. |

---

### 4.10 Engineering — Platform lead / Staff engineer

| | |
|--|--|
| **Mission** | Durable, secure control plane; correct placement, encryption, rebuild, proof. |
| **Accountable for** | `server/`, architecture decisions, prod topology ([PRODUCTION_TOPOLOGY.md](./PRODUCTION_TOPOLOGY.md)). |
| **R** | APIs, workers, DB migrations, admin security, observability (Prometheus, OTEL). |
| **CI** | `.github/workflows/ci.yml`, `server/tests/` (11 tests baseline; expand with QA). |

---

### 4.11 Software engineers (backend / full-stack)

| | |
|--|--|
| **Mission** | Ship prioritized backlog: durability, billing hooks, dashboards, fleet APIs. |
| **Repo** | `server/` primary; `agent/` for protocol changes; `server/app/web/` for internal consoles. |
| **Before merge** | Tests, no secrets in git, follow `APP_ENV` / prod validation in [startup](../server/app/startup.py). |
| **Consult** | PM for scope; SRE for deploy; Security for auth changes. |

---

### 4.12 Software engineers (agent / edge)

| | |
|--|--|
| **Mission** | Reliable host client: heartbeat, chunk sync, proof responses, token rotation. |
| **Repo** | `agent/`, `mobile/`, packaging scripts under `scripts/packaging/`. |
| **Works with** | Supply on installer UX; Platform on protocol and security (mTLS, cert fingerprint). |

---

### 4.13 Site reliability / DevOps (Platform)

| | |
|--|--|
| **Mission** | API uptime, deploys, backups, cron (stale-sweep, vest-month, rebuild). |
| **Owns** | [SERVER_DEPLOYMENT.md](./SERVER_DEPLOYMENT.md), [API_GATEWAY.md](./API_GATEWAY.md), `scripts/ops-cron.*`, TLS/mTLS. |
| **On-call** | Rebuild queue depth, heartbeat drought, DB/blob store health. |
| **Dashboards** | `/leadership`, `/app/platform`, Prometheus scrape. |

---

### 4.14 Security engineer (Platform or shared)

| | |
|--|--|
| **Mission** | Threat model, access control, incident response, SOC2 evidence with Legal. |
| **Focus** | Admin/OIDC/mTLS, KMS, content policy, agent token lifecycle, secret management. |
| **Reference** | [compliance/SOC2_CONTROL_MAPPING.md](../compliance/SOC2_CONTROL_MAPPING.md), [KMS_DESIGN.md](./KMS_DESIGN.md). |

---

### 4.15 Data / ML (optional, later)

| | |
|--|--|
| **Mission** | Placement optimization, churn prediction, fraud scoring — **after** baseline metrics are trustworthy. |
| **Consulted** | Platform; does not block P0 durability. |

---

### 4.16 Finance / FP&A

| | |
|--|--|
| **Mission** | Living unit economics: fill rate, host half-life, relay/egress margin, host pool vs revenue. |
| **Uses** | [PRICING.md](./PRICING.md), `/admin/unit-economics`, leadership metrics. |
| **Partners** | CEO (board), Demand (pricing exceptions), Supply (payout caps). |

---

### 4.17 Marketing (with CEO / PM)

| | |
|--|--|
| **Mission** | Beachhead narrative — **archive / regional / egress**, not “cheaper S3 everywhere.” |
| **Aligns** | Public host types with supply phase table ([CEO_STRATEGY.md](./CEO_STRATEGY.md) §2). |
| **Uses** | Approved legal copy only; no customer logos without CS approval. |

---

### 4.18 People / HR (when hired)

| | |
|--|--|
| **Mission** | Hiring, onboarding, policies, equipment, background checks for finance/admin roles. |
| **Uses** | This doc + role-specific week-1 checklists below. |

---

### 4.19 QA / Test engineering

| | |
|--|--|
| **Mission** | Release confidence: automated regression, release test plans, design-partner smoke. |
| **Accountable for** | Test strategy, CI health, escape tracking, evidence for customer SLA claims. |
| **Baseline automated** | `cd server && pytest -q tests/` (register, onboard+fleet, ingest E2E, revenue pool, admin, crypto). |
| **Manual / staging** | |

| Scenario | Steps | Owner |
|----------|--------|--------|
| Customer onboard | `/onboard/customer` → `/app/company` → create bucket | QA |
| IoT fleet | Enrollment token → `/app/host` enroll → fleet table | QA |
| Host earn path | Agent onboard → heartbeats → proof (staging) | QA + Supply |
| Customer PUT/GET | Object round-trip + SLA dashboard | QA |
| Admin | Metrics, IoT registry, suspend (staging only) | QA + Security |
| Prod smoke | `/health`, cron jobs with admin key | SRE + QA |

| **Files to extend** | `server/tests/`, CI workflow, [TEST_PLAN.md](./TEST_PLAN.md), [BACKLOG.md](./BACKLOG.md). |
| **Escalates** | Sev-1 durability/security → Platform on-call; customer comms → CS. |

---

### 4.20 QA manual / UAT (IC)

| | |
|--|--|
| **Mission** | Exploratory testing on dashboards and agents before partner releases. |
| **Checklists** | Browsers on `/app/company`, `/app/host`; Windows + Linux agent install per [INSTALLATION.md](./INSTALLATION.md). |
| **Reports** | Repro steps, env version (`/health` → `version`), logs — no customer PII in tickets. |

---

## 5. Who talks to whom (quick matrix)

| If you need… | Go to… |
|--------------|--------|
| Pricing or invoice logic | Finance + Demand |
| Host payout dispute | Finance + Supply |
| API outage / degraded SLA | Platform / SRE → CS informs customer |
| Illegal content / suspend | Legal + Platform admin |
| New customer region / tier | CEO + PM + Platform |
| Contract / MSA | Legal + Demand |
| Installer broken on Windows Pi | Supply + Agent engineering |
| Test release sign-off | QA + Platform lead |

---

## 6. Week-one onboarding (all employees)

1. Read [PROJECT_IDEA.md](./PROJECT_IDEA.md) and this guide (your section).  
2. Clone repo; run [INSTALLATION.md](./INSTALLATION.md) (server + one agent in dev).  
3. Walk through [DASHBOARDS.md](./DASHBOARDS.md) flows once.  
4. Know where **secrets** live (never commit `.env`, API keys, agent tokens).  
5. Join weekly metrics review (Supply / Demand / Platform numbers).  
6. Role-specific checklist below.

### Role-specific week one

| Role | Additional actions |
|------|---------------------|
| **CEO** | Confirm beachhead shortlist; assign Q1 OKR owners ([CEO_STRATEGY.md](./CEO_STRATEGY.md) §10). |
| **Legal** | Review `docs/legal/` templates; define prod data gate. |
| **PM** | Map design partner journey to `/app/company` + SLA API gaps. |
| **Sales / CS** | Demo script from [DASHBOARDS.md](./DASHBOARDS.md); learn bootstrap vs onboard flags. |
| **Supply** | Send [AGENT_INSTALL.md](./AGENT_INSTALL.md) to test host; monitor `/admin/metrics`. |
| **Engineering** | Pass CI locally; read [ARCHITECTURE.md](./ARCHITECTURE.md). |
| **SRE** | Staging deploy per [SERVER_DEPLOYMENT.md](./SERVER_DEPLOYMENT.md); cron dry-run. |
| **QA** | Run full pytest; file first test gap ticket for your beachhead. |
| **Finance** | Reconcile [PRICING.md](./PRICING.md) with `/admin/unit-economics` sample export. |

---

## 7. Product surfaces everyone should know

| Surface | URL (dev) | Who uses it |
|---------|-----------|-------------|
| Customer onboarding | `/onboard/customer` | Demand, CS, QA |
| Company console (storage + IoT) | `/app/company` | Customers, CS, Sales demo |
| Host device app | `/app/host` | Supply, hosts, QA |
| Platform IoT registry | `/app/platform` | SRE, Platform, Security |
| Leadership metrics | `/leadership` | CEO, Finance, leads |
| OpenAPI | `/docs` (dev only) | Engineering, QA |

---

## 8. What is built vs what is still open

**Built (engineering):** See [CEO_IMPLEMENTATION.md](./CEO_IMPLEMENTATION.md) — rebuild worker, SLA, proof penalties, dashboards, fleet enrollment, CI tests.

**Still open:** [BACKLOG.md](./BACKLOG.md) (all tasks by priority) · [CEO_PENDING.md](./CEO_PENDING.md) (executive summary) — legal, Stripe/Connect, KYC, GTM OKRs.

**Do not tell customers or hosts** that open items are “done” until Legal/Finance/CEO agree.

---

## 9. Security & data handling (all staff)

- **Customer objects** are encrypted; hosts see **ciphertext only**.  
- **Do not** paste API keys, agent tokens, or customer payloads into Slack/email/tickets.  
- **Admin keys** are individual; use IP allowlist or OIDC in production ([API_GATEWAY.md](./API_GATEWAY.md)).  
- Report suspected breach or illegal content to **Security + Legal** immediately.  
- Lost laptop with prod access → SRE + Security same day.

---

## 10. Document index (source of truth)

Full numbered list: **[DOCUMENT_INDEX.md](./DOCUMENT_INDEX.md) (Doc 00)**.

| Doc | Topic | Document |
|-----|-------|----------|
| 01 | Vision & pitch | [PROJECT_IDEA.md](./PROJECT_IDEA.md) |
| 02 | Strategy & OKRs | [CEO_STRATEGY.md](./CEO_STRATEGY.md) |
| 03 | All-hands (this guide) | [EMPLOYEE_GUIDE.md](./EMPLOYEE_GUIDE.md) |
| 10 | Implementation status | [CEO_IMPLEMENTATION.md](./CEO_IMPLEMENTATION.md) |
| 11 | Task backlog (P0–P2) | [BACKLOG.md](./BACKLOG.md) |
| 12 | Remaining non-code work | [CEO_PENDING.md](./CEO_PENDING.md) |
| 14 | Test & release matrix | [TEST_PLAN.md](./TEST_PLAN.md) |
| 15 | Go-live gates & runbook | [GO_LIVE_PLAN.md](./GO_LIVE_PLAN.md) |
| 05 | Install & dev setup | [INSTALLATION.md](./INSTALLATION.md) |
| 06 | Web apps | [DASHBOARDS.md](./DASHBOARDS.md) |
| 07 | Host rollout | [AGENT_INSTALL.md](./AGENT_INSTALL.md) |
| 16 | Production deploy | [SERVER_DEPLOYMENT.md](./SERVER_DEPLOYMENT.md) |
| 04 | Architecture | [ARCHITECTURE.md](./ARCHITECTURE.md) |
| 08 | Pricing | [PRICING.md](./PRICING.md) |

---

## 11. Revision log

| Date | Version | Change |
|------|---------|--------|
| 2026-12-26 | 0.1 draft | Initial all-hands handbook from CEO through QA |
| 2026-12-26 | 0.1 draft | Linked [BACKLOG.md](./BACKLOG.md) and [TEST_PLAN.md](./TEST_PLAN.md) |

**Maintainer:** Chief of staff or CEO delegate — update when org or v0.7+ product changes materially.

---

*CrowdStorage — internal use only. Not for distribution outside the company without Legal approval.*