# CEO strategy — CrowdStorage

> **Doc 02** · [Document index](./DOCUMENT_INDEX.md)

This document captures executive-level direction for turning the CrowdStorage prototype into a **viable company**: positioning, legal guardrails, product priorities, unit economics, organization, repo changes, metrics, and near-term decisions.

It complements the company narrative ([PROJECT_IDEA.md](./PROJECT_IDEA.md)), technical docs ([ARCHITECTURE.md](./ARCHITECTURE.md), [SERVER_DEPLOYMENT.md](./SERVER_DEPLOYMENT.md)), and commercial models ([PRICING.md](./PRICING.md)).

---

## 1. What we are building

A **two-sided marketplace**:

| Side | Who | Value |
|------|-----|--------|
| **Supply** | Hosts (PC, Pi, edge boxes) | Earn for allocated, reliable storage + bandwidth |
| **Demand** | Businesses | S3-style storage with edge economics and regional spread |

The codebase is a **control plane + agent MVP** (**v0.6** in repo). The company must add **counsel-signed legal, live billing/payouts, and focused go-to-market execution** on top of shipped durability and dashboards ([CEO_IMPLEMENTATION.md](./CEO_IMPLEMENTATION.md)).

---

## 2. Positioning (first 90 days)

### Do not lead with “cheaper S3”

Hyperscalers win on **standard hot** object storage. CrowdStorage should win where buyers care about:

- **Cost at rest** (archive, backup, infrequent access)
- **Regional / sovereignty** narratives (data spread, residency-friendly placement)
- **Egress economics** (CDN origin spillover, large restore patterns)

### Beachhead (pick one)

Choose **one** initial segment and own it for 12–18 months, for example:

- Indian SaaS **backup / file retention**
- EU **GDPR-adjacent archive** (with legal review)
- Game / media **patch and asset cold storage**

**One ICP, one SKU, one sales motion.**

### Host supply: controlled before broad

| Phase | Host types |
|-------|------------|
| **Now** | Windows/Linux with wired network; Raspberry Pi via partners |
| **Later** | Fleet / SMB managed devices |
| **Last** | Consumer mobile (background limits, fraud, support cost) |

Public messaging should match what we can **support and meter**, not “every device in the world” on day one.

---

## 3. Legal and trust (before production customer data)

| Current state | Required change |
|---------------|-----------------|
| [TERMS_OUTLINE.md](./TERMS_OUTLINE.md) only | Full **Terms of Service**, **Privacy Policy**, **Host Agreement**, **Customer Agreement** |
| Replication described internally | Legally disclose **encrypted fragments on third-party devices**; keep UX simple |
| Admin suspend/wipe in API | Written **AUP**, abuse process, **law-enforcement** playbook |
| KYC admin hook | Production **KYC + payouts** (e.g. Stripe Connect, Wise, local compliant rails) |

**Gate:** No real customer payloads until counsel reviews and **cyber liability** insurance is scoped.

---

## 4. Product roadmap (CEO priority order)

Durability and buyer trust beat new API surface.

### P0 — Durability and operations

1. **Rebuild queue** when agents go offline (today: placement + wipe; need automatic re-replication and tracking).
2. **SLA-facing dashboard** for customers: logical bytes, tier, active replicas, restore status.
3. **Proof-of-storage** at scale: audit metrics, payout impact, host warnings before suspension.

### P1 — Security (buyer / board questions)

| Item | Direction |
|------|-----------|
| Encryption | Per-object DEK; roadmap to KMS/HSM; agents store **ciphertext only** |
| Agent auth | Short-lived tokens or **mTLS**; rotation |
| Admin / bootstrap | Not on public internet; SSO, IP allowlist, or internal scheduler only |
| Blobs | Production: **object store** (S3/GCS/Azure), not local disk on API VM |

### P2 — Host and customer experience

- **Web host dashboard** (wallet, uptime, allocation)—not CLI-only.
- **Single-click installers** (MSI, `.deb`, Pi image)—replace git+pip for mainstream users.
- **Mobile host product**: separate roadmap; default **Wi‑Fi + charging** for sync.

### De-prioritize (until supply KPIs hit)

- Full S3 API compatibility
- Multiple public storage tiers
- Global multi-region marketing

---

## 5. Unit economics

See [PRICING.md](./PRICING.md) for list prices. Executive ownership requires **living models**, not constants in code alone.

### Variables to model monthly

| Variable | Why it matters |
|----------|----------------|
| **Fill rate** | Allocated GB vs GB actually holding billable replicas |
| **Host half-life** | Churn drives rebuild cost and durability risk |
| **Egress + relay** | NAT-heavy hosts need **priced relay GB**—do not silently absorb |
| **Replication factor** | 3× / 5× directly hits margin and host pool |

### Payout philosophy

Move from demo accrual to **revenue-linked pool**:

```text
monthly_provider_pool = customer_revenue × (1 - platform_fee)
host_share_i = pool × (score_i / Σ scores)
```

Hosts should see **real money tied to customers**, with score breakdown (uptime, region, bandwidth, proof pass rate).

### Fees

- **Platform fee (~25%)** acceptable early; reserve **15–20%** for host acquisition partners at scale.
- Cap **per-host monthly payout** until fraud and attestation mature.

---

## 6. Organization (mental model)

| Function | Owns |
|----------|------|
| **Supply** | Installer, host ToS, payouts, support, host NPS |
| **Demand** | API, metering, billing, SOC2 narrative, enterprise sales |
| **Platform** | Placement, encryption, proof, fraud, rebuild |

### Hiring order (if funded)

1. Legal (fractional → retainer)
2. PM for **one** vertical beachhead
3. First **enterprise AE** or founder-led sales with PM support
4. Host support lead

Avoid adding backend headcount before **durability + installer + billing** are owned.

### Partnerships (supply)

PC repair chains, ISPs, universities, MSPs—**B2B2C host acquisition** instead of only direct consumer install.

---

## 7. Changes to this repository (engineering alignment)

| Priority | Change |
|----------|--------|
| P0 | `dev` / `staging` / `prod`; remove `customers/bootstrap` from production builds |
| P0 | Admin authentication; rate limits; agent token rotation |
| P0 | Rebuild queue + replica health metrics |
| P1 | Postgres + external blob store; no SQLite in prod |
| P1 | Observability: heartbeats/min, rebuild backlog, proof failure rate, margin inputs |
| P1 | Host web app (wallet, uptime, allocation) |
| P2 | Installers (MSI/deb); compliance folder (SOC2 control mapping) |
| P2 | Per-object DEK + KMS integration design |

---

## 8. Weekly metrics (leadership dashboard)

### Supply

- Active **qualified** agents
- GB **allocated** vs GB **utilized**
- 7-day host retention
- Proof-of-storage **pass rate**
- Mean time to recover replica count after host loss

### Demand

- Logical **GB-months** (paying)
- Egress GB
- Pipeline: logos, trials, design partners

### Platform

- **Gross margin** after host pool and relay/transit
- Rebuild queue depth and age
- Security incidents / suspensions

### Trust

- Policy violations, content flags
- Payout disputes and chargebacks

---

## 9. Executive decisions (recommended now)

| Decision | Rationale |
|----------|-----------|
| **Freeze mobile-as-host** until desktop/edge supply proves durability | OS limits, fraud, support cost |
| **One public pricing tier** at launch | Prove restore SLA before archive SKUs |
| Brand earnings as **monthly bank transfer**, not “crypto wallet” | Compliance and trust |
| **Cap host payouts** early | Fraud and gaming |
| **Design partner program** | One paying customer + ~500 hosts in **one region** before “global” launch |

---

## 10. Quarterly OKRs (Year 1) — engineering status v0.6

Legend: ✅ engineering in repo · ☐ legal/ops/sales · ◐ partial (config/go-live)

### Q1 — Trust foundation

- **O:** Legally able to hold customer data in one jurisdiction  
  - ☐ **KR:** Signed host + customer agreements (counsel)  
  - ☐ **KR:** KYC/payout path selected and integrated (Stripe Connect / Wise)  
  - ✅ **KR:** Prod deploy recipe: TLS/mTLS ([API_GATEWAY.md](./API_GATEWAY.md)), no public admin/bootstrap ([PRODUCTION_TOPOLOGY.md](./PRODUCTION_TOPOLOGY.md))  
- **O:** Prove durability story to one design partner  
  - ✅ **KR:** Rebuild queue + background worker live  
  - ✅ **KR:** Median re-replica metric (`/admin/unit-economics`, Prometheus); target &lt;24h is **ops SLO**  
  - ✅ **KR:** Customer onboarding (`/onboard/customer`) + company console (`/app/company`) + SLA API  
  - ✅ **KR:** IoT fleet enrollment for design partners ([DASHBOARDS.md](./DASHBOARDS.md))  

### Q2 — Supply in one region

- **O:** Repeatable host onboarding  
  - ✅ **KR:** Installers: `.deb`, Windows `.exe`, WiX **MSI** template, Pi **cloud-init** image recipe  
  - ☐ **KR:** 500 qualified hosts (growth)  
  - ☐ **KR:** &gt;70% proof pass rate (measured via `/admin/metrics`)  
- **O:** Revenue-linked payouts  
  - ◐ **KR:** Pool logic + tests (`revenue_pool.py`); **first customer invoice** needs Stripe go-live  
  - ✅ **KR:** Pool split matches [PRICING.md](./PRICING.md) in code  

### Q3 — Demand repeatability

- **O:** Second paying customer same vertical  
  - ☐ **KR:** Reference case study  
  - ☐ **KR:** &lt;5% monthly unavailability events (operate SLA + rebuild SLO)  

### Q4 — Scale or pivot

- **O:** Unit economics visible  
  - ✅ **KR:** Fill rate, relay, rebuild median — `/admin/unit-economics` + `/leadership`  
  - ☐ **KR:** Gross margin positive on storage line (finance model + live revenue)  

Adjust quarters after beachhead selection (Section 2).

---

## 11. Risks (board-level)

| Risk | Mitigation |
|------|------------|
| Mass host churn | Vesting, proof-of-storage, replication, rebuild queue |
| Illegal content | AUP, hashing/blocklist, suspend/wipe, legal process |
| Buyer distrust of crowd | Encryption, SLA dashboard, SOC2 roadmap, design partner references |
| Margin collapse on egress | Relay pricing, tier caps, partner transit |
| Regulatory (payments, data) | KYC partner, regional counsel, data residency options |

---

## 12. Document map

**Master order:** [DOCUMENT_INDEX.md](./DOCUMENT_INDEX.md) (Doc **00**).

| Audience | Documents (by number) |
|----------|------------------------|
| Engineers | Doc **04** [ARCHITECTURE.md](./ARCHITECTURE.md), **16** [SERVER_DEPLOYMENT.md](./SERVER_DEPLOYMENT.md), **06** [DASHBOARDS.md](./DASHBOARDS.md) |
| Hosts | Doc **07** [AGENT_INSTALL.md](./AGENT_INSTALL.md), `/app/host`, **09** [TERMS_OUTLINE.md](./TERMS_OUTLINE.md) |
| Customers | Doc **06** [DASHBOARDS.md](./DASHBOARDS.md), `/onboard/customer`, `/app/company` |
| Finance / product | Doc **08** [PRICING.md](./PRICING.md) |
| Leadership / investors | Doc **01** [PROJECT_IDEA.md](./PROJECT_IDEA.md), **02** (this file) |
| All employees | Doc **03** [EMPLOYEE_GUIDE.md](./EMPLOYEE_GUIDE.md) |
| Backlog & QA | Doc **11** [BACKLOG.md](./BACKLOG.md), **14** [TEST_PLAN.md](./TEST_PLAN.md) |
| Go-live | Doc **15** [GO_LIVE_PLAN.md](./GO_LIVE_PLAN.md) |

---

## Summary

The technical direction—**encrypt, replicate, score, vest, prove**—matches a real business. The company wins by **narrowing market focus**, **closing legal and durability gaps**, **linking payouts to revenue**, and **shipping host and buyer experiences** that feel like a storage company—not a science project.

**Next step:** Select beachhead (region + vertical), assign Q1 KRs, and align the engineering backlog to P0 items in Section 7.

**Implementation tracking:** [CEO_IMPLEMENTATION.md](./CEO_IMPLEMENTATION.md) (v0.6). **Non-engineering:** [CEO_PENDING.md](./CEO_PENDING.md).