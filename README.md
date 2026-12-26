# CrowdStorage — Distributed edge storage prototype

CrowdStorage is an early prototype exploring whether storage on managed PCs, Raspberry Pis, and other edge devices can support a focused business storage workload. The intended platform coordinates agents, encrypted data placement, telemetry, customer APIs, and host accounting; reliable recovery, buyer demand, legal readiness, and production economics still need validation.

**Status:** Not production-ready. Use synthetic data in local or staging environments only; follow the [go-live gates](docs/GO_LIVE_PLAN.md) before any production customer data or external service claims.

## Repository layout

**Doc numbers:** [docs/DOCUMENT_INDEX.md](docs/DOCUMENT_INDEX.md) (Doc **00** — master reading order).

| Doc | Path | Role |
|-----|------|------|
| 00 | `docs/DOCUMENT_INDEX.md` | Numbered index and suggested reading paths |
| 01 | `docs/PROJECT_IDEA.md` | CEO vision, problem/solution, business model |
| 02 | `docs/CEO_STRATEGY.md` | Executive strategy, OKRs, priorities, risks |
| 03 | `docs/EMPLOYEE_GUIDE.md` | All-hands — roles CEO → QA, RACI |
| 04 | `docs/ARCHITECTURE.md` | System design, replication, security |
| 05 | `docs/INSTALLATION.md` | **Server + agent installation (start here)** |
| 06 | `docs/DASHBOARDS.md` | Customer onboarding, company IoT, host web apps |
| 07 | `docs/AGENT_INSTALL.md` | Host install + text for users |
| 08 | `docs/PRICING.md` | Customer billing vs agent payouts |
| 09 | `docs/TERMS_OUTLINE.md` | Uptime, withdrawals, replication disclosure |
| 10 | `docs/CEO_IMPLEMENTATION.md` | Implemented from CEO strategy in code |
| 11 | `docs/BACKLOG.md` | Missing tasks — IDs, owners, P0–P2 |
| 12 | `docs/CEO_PENDING.md` | Remaining / partial work (executive summary) |
| 13 | `docs/IMPLEMENTATION_ROADMAP.md` | Step-by-step build plan (production / enterprise) |
| 14 | `docs/TEST_PLAN.md` | CI, staging matrix, release sign-off |
| 15 | `docs/GO_LIVE_PLAN.md` | Staging → design partner → GA gates & runbook |
| 16 | `docs/SERVER_DEPLOYMENT.md` | Production API deploy, TLS, cron, backups |
| 17 | `docs/PRODUCTION_TOPOLOGY.md` | Prod env matrix (DB, blobs, KMS, admin) |
| 18 | `docs/API_GATEWAY.md` | Admin SSO, agent mTLS |
| 19 | `docs/PERFORMANCE.md` | DB, telemetry cache, scripts, tuning |
| 20 | `docs/KMS_DESIGN.md` | KMS / HSM integration design |
| 21 | `docs/MOBILE_IOT.md` | Mobile & IoT deployment notes |
| 22.x | `docs/legal/` | ToS, privacy, host/customer agreements, AUP |
| 23 | `compliance/SOC2_CONTROL_MAPPING.md` | SOC 2 control mapping (roadmap) |
| 24 | `docs/BEACHHEAD_STRESS_TEST.md` | Beachhead comparison (India vs EU vs media) |
| 25 | `docs/WHATIF_BEACHHEAD.md` | What-if A / What-if B scenario futures |
| — | `scripts/` | `setup`, `run-server`, `run-agent`, `ops-cron` |
| — | `server/` | Control plane + customer S3-like API |
| — | `agent/` | Desktop / Pi background agent (Python 3.11+) |
| — | `mobile/` | iOS / Android host app (Expo React Native) |

**Full install steps:** [docs/INSTALLATION.md](docs/INSTALLATION.md) (server + agent).

## Quick start (scripts)

**Windows (PowerShell):**

```powershell
.\scripts\setup.ps1
.\scripts\run-server.ps1
# new terminal:
.\scripts\run-agent.ps1 onboard --email you@example.com --allocate-gb 50
.\scripts\run-agent.ps1 run
```

**Linux / macOS:**

```bash
chmod +x scripts/*.sh
./scripts/setup.sh
./scripts/run-server.sh
./scripts/run-agent.sh onboard --email you@example.com --allocate-gb 50
./scripts/run-agent.sh run
```

Open http://localhost:8000/docs for OpenAPI. Web UIs: [docs/DASHBOARDS.md](docs/DASHBOARDS.md). Efficiency: [docs/PERFORMANCE.md](docs/PERFORMANCE.md).

**Production server:** `RELOAD=0 WORKERS=4 ./scripts/run-server.sh`

**Cron helpers:** `BASE_URL=https://api.example.com ./scripts/ops-cron.sh stale-sweep`

## Web apps (v0.7)

| App | URL |
|-----|-----|
| Customer onboarding | `/onboard/customer` |
| Company IoT console | `/app/company` |
| Host device management | `/app/host` |
| Platform IoT registry | `/app/platform` |

See [docs/DASHBOARDS.md](docs/DASHBOARDS.md).

## Features (v0.7)

- **Customer onboarding** wizard + `POST /api/v1/customers/onboard`
- **Company IoT console** — fleet enrollment tokens, device telemetry, buckets, SLA
- **Host device app** — allocation, fleet enroll, wallet, `GET /api/v1/agents/me/device`
- **Platform IoT registry** — `GET /api/v1/admin/iot/devices`
- **Billing** — usage invoices (draft), Stripe webhooks, disputes list ([BACKLOG.md](docs/BACKLOG.md) `PAY-*`)
- **Security** — API key rotation + audit, email verification, KYC stub, Connect onboarding link

Prior releases: [docs/CEO_IMPLEMENTATION.md](docs/CEO_IMPLEMENTATION.md). OKRs: [docs/CEO_STRATEGY.md](docs/CEO_STRATEGY.md) §10.

## Features (v0.2 base)

- Encrypted object ingest, shard/replica placement, agent blob download  
- Proof-of-storage challenges on heartbeat  
- Trust tiers (standard / verified / premier) + KYC admin hook  
- Mobile fairness scoring (Wi‑Fi + charging)  
- Monthly vesting, offline forfeiture, agent decommission  
- Customer GET/PUT, usage estimate, admin suspend/wipe  

**Cron suggestions:** `POST /api/v1/admin/ledger/vest-month` (monthly), `POST /api/v1/agents/internal/stale-sweep` (every 15m).

## Roadmap

See [docs/BACKLOG.md](docs/BACKLOG.md). Remaining highlights: live Stripe/Connect keys, counsel + insurance, SSO/RBAC, Redis/streaming blobs, GTM OKRs.

## License

Proprietary — adjust before production use.