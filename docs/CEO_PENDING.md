# CEO strategy — pending work (non-engineering)

> **Doc 12** · [Document index](./DOCUMENT_INDEX.md)

**Repo v0.7.** Shipped engineering: [CEO_IMPLEMENTATION.md](./CEO_IMPLEMENTATION.md). Dashboards: [DASHBOARDS.md](./DASHBOARDS.md).

**Task list:** [BACKLOG.md](./BACKLOG.md) · **QA:** [TEST_PLAN.md](./TEST_PLAN.md) · **Go-live:** [GO_LIVE_PLAN.md](./GO_LIVE_PLAN.md).

---

## Engineering complete (reference)

| Area | Deliverable |
|------|-------------|
| Control plane v0.5 | [PRODUCTION_TOPOLOGY.md](./PRODUCTION_TOPOLOGY.md), KMS, OTEL, installers |
| Customer UX v0.6 | Onboarding wizard, company IoT console, host device app, platform registry |
| APIs | `/api/v1/customers/*`, fleet enroll, `admin/iot/devices` |
| Tests | 19 pytest cases (onboard, ingest, revenue, billing, security) |

---

## Still pending (not code-complete)

### Legal & compliance
Counsel-reviewed agreements; cyber insurance; SOC 2 audit; **server-side** click-wrap audit log (wizard captures acceptance timestamp only today).

### Payments
Live Stripe Billing + Connect; KYC provider integration; disputes process.

### Product polish (optional)
Customer API key rotation UI; RBAC / SSO for company console; branded email verify on onboard.

### GTM & OKRs
Buyer discovery, beachhead selection, design partner, pilot-sized host cohort, proof pass SLO, reference customers, and gross margin — see [CEO_STRATEGY.md](./CEO_STRATEGY.md) §10 and [BACKLOG.md](./BACKLOG.md) (`GTM-008` and related items).

### De-prioritized
Full S3 API, erasure coding, CSAM/flagger integrations (see **DEP-*** in [BACKLOG.md](./BACKLOG.md)).

### Engineering gaps (still in backlog)
Mobile fleet enrollment UI/API parity; live Stripe/KYC; click-wrap audit server record; performance items in [PERFORMANCE.md](./PERFORMANCE.md) (**PERF-***).