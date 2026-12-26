# CrowdStorage backlog — missing tasks

> **Doc 11** · [Document index](./DOCUMENT_INDEX.md)

**Version:** v0.7 repo · **Updated:** 2026-12-26

Tracked work not yet **done** or not **go-live**. Engineering “built” items live in [CEO_IMPLEMENTATION.md](./CEO_IMPLEMENTATION.md). Executive OKR checkboxes: [CEO_STRATEGY.md](./CEO_STRATEGY.md) §10.

**Legend:** `☐` open · `◐` partial (stub/config) · `—` de-prioritized

| ID | Status |
|----|--------|
| Task rows use ☐ / ◐ / — in **Status** column |

---

## P0 — Gate production customer data

| ID | Status | Task | Owner | Notes |
|----|--------|------|-------|-------|
| LEG-001 | ☐ | Counsel review + sign **ToS, Privacy, Host Agreement, Customer Agreement** (`docs/legal/`) | Legal | Templates only today |
| LEG-002 | ☐ | Scope and bind **cyber liability** insurance | Legal + Finance | Gate in [CEO_STRATEGY.md](./CEO_STRATEGY.md) §3 |
| ENG-001 | ✅ | **Server-side click-wrap audit log** (terms acceptance, IP, doc version) | Platform | Added `TermsAcceptanceAudit` and `/api/v1/admin/terms-acceptance` |
| PAY-001 | ◐ | **Stripe Billing** live (customer invoices, webhooks) | Demand + Platform | Models + draft invoice + webhooks: `services/stripe_billing.py`; needs `stripe` pkg + live keys |
| PAY-002 | ◐ | **Stripe Connect** (or compliant rail) for host KYC + payouts | Finance + Platform | `POST /agents/me/payout/connect-link` |
| PAY-003 | ◐ | **Disputes / chargeback** playbook + tooling hooks | Finance + Demand | `charge.dispute.created` → `billing_disputes` + admin list |
| OPS-001 | ☐ | **Production deploy** per [PRODUCTION_TOPOLOGY.md](./PRODUCTION_TOPOLOGY.md) (Postgres, external blobs, no public bootstrap) | SRE | Recipe in repo; env-specific |
| GTM-008 | ☐ | **Validate buyer demand** in no more than two candidate segments | CEO + Demand | 10–15 buyer interviews; record current solution, pain, restore needs, procurement blockers, and pilot willingness; complete before locking GTM-001 or scaling host recruitment |
| GTM-001 | ☐ | **Select beachhead** (region + vertical); set `BEACHHEAD_REGION` / messaging | CEO + PM | Choose from documented discovery evidence; one ICP per [CEO_STRATEGY.md](./CEO_STRATEGY.md) §2 |
| GTM-002 | ☐ | **Design partner** signed + first real payloads (after LEG-001/002) | CEO + Demand | Q1 OKR |

---

## P1 — Design partner readiness

| ID | Status | Task | Owner | Notes |
|----|--------|------|-------|-------|
| GTM-003 | ☐ | **Qualified host cohort sized to design-partner demand** | Supply + Growth | Defer a 500-host growth target until validated demand, pilot recovery, retention, and unit economics justify expansion |
| GTM-004 | ☐ | **>70% proof pass rate** sustained (monitor `/admin/metrics`) | Supply + SRE | Measured in prod |
| OPS-002 | ☐ | Operate **rebuild median &lt;24h** SLO | SRE | Metric exists; ops target |
| PAY-004 | ☐ | **First paying customer invoice** end-to-end (PAY-001 + usage) | Finance + Demand | Pool logic + tests in repo |
| QA-001 | ☐ | **Design partner release sign-off** per [TEST_PLAN.md](./TEST_PLAN.md) §4 | QA | — |
| ENG-002 | ✅ | **Mobile app: fleet enrollment** (`POST /agents/me/fleet/enroll`) | Agent / mobile | Added mobile enrollment API and dashboard form |
| ENG-003 | ◐ | **Integrate KYC provider** (replace manual `kyc-verify` admin path) | Platform + Finance | Stub: `services/kyc.py`, agent `/me/kyc/*`; swap adapter for production provider |

---

## P2 — Product polish & scale

| ID | Status | Task | Owner | Notes |
|----|--------|------|-------|-------|
| ENG-004 | ✅ | **Customer API key rotation** UI + audit | Demand + Platform | `/customers/me/rotate-api-key`, company **Security** tab |
| ENG-005 | ☐ | **SSO / RBAC** for company console | Platform + Security | `CUSTOMER_SSO_ENABLED` flag only; OIDC not wired |
| ENG-006 | ◐ | **Branded email verification** on customer onboard | Demand + Platform | Token + resend + verify API; logs in dev (wire ESP for prod) |
| LEG-003 | ☐ | **SOC 2 Type I/II** audit (mapping: `compliance/SOC2_CONTROL_MAPPING.md`) | Legal + Security | Roadmap doc only |
| PERF-001 | ✅ | **Materialized uptime** on `agents` row | Platform | `agents.uptime_ratio_7d` updated each heartbeat |
| PERF-002 | ☐ | **Redis** for proof nonces + distributed rate limits | Platform | — |
| PERF-003 | ☐ | **Streaming / range** blob download to agents | Platform | — |
| PERF-004 | ◐ | **Dedicated ingest worker** (rebuild worker exists: `workers/rebuild_worker.py`) | Platform | Split ingest from API process |
| DOC-001 | ✅ | Keep **CEO_STRATEGY §1** version line aligned with release | Chief of staff | Updated 2026-12-26 |
| GTM-005 | ☐ | **Second paying customer** + reference case study | Demand | Q3 OKR |
| GTM-006 | ☐ | **&lt;5% monthly unavailability** events for paying customers | SRE + CS | Operate SLA + rebuild |
| GTM-007 | ☐ | **Gross margin positive** on storage line (model + live revenue) | Finance | Q4 OKR |

---

## De-prioritized (do not schedule until supply KPIs hit)

| ID | Status | Task | Owner |
|----|--------|------|-------|
| DEP-001 | — | Full **S3 API** compatibility | Platform |
| DEP-002 | — | **Erasure coding** at scale | Platform |
| DEP-003 | — | **CSAM / advanced content-flagger** integrations | Legal + Platform |
| DEP-004 | — | **Mobile-as-primary host** broad launch | Supply | Gated: `ALLOW_MOBILE_HOSTS` |

---

## Documentation maintenance

| ID | Status | Task | Owner |
|----|--------|------|-------|
| DOC-002 | ☐ | Refresh [EMPLOYEE_GUIDE.md](./EMPLOYEE_GUIDE.md) after hires / beachhead | HR + CEO |
| DOC-003 | ☐ | Extend [TEST_PLAN.md](./TEST_PLAN.md) when v0.7+ APIs ship | QA |

---

## How to use

Use [GO_LIVE_PLAN.md](./GO_LIVE_PLAN.md) for launch phases, hard gates, and ops runbook. Use [IMPLEMENTATION_ROADMAP.md](./IMPLEMENTATION_ROADMAP.md) for the step-by-step build sequence for remaining engineering work.

1. **Sprint planning:** Pull from P0 → P1; do not start DEP-* without CEO exception.  
2. **Status updates:** Edit **Status** in this file; mirror ☐/◐ in [CEO_PENDING.md](./CEO_PENDING.md) summary if needed.  
3. **Done:** Move row to [CEO_IMPLEMENTATION.md](./CEO_IMPLEMENTATION.md) or strike through with date in commit message.  
4. **Tests:** New P1 features need pytest + manual row in [TEST_PLAN.md](./TEST_PLAN.md).

---

*Related:* [CEO_PENDING.md](./CEO_PENDING.md) (executive summary) · [CEO_IMPLEMENTATION.md](./CEO_IMPLEMENTATION.md) (shipped)