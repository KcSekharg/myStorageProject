# CEO strategy — implementation status

> **Doc 10** · [Document index](./DOCUMENT_INDEX.md)

Maps [CEO_STRATEGY.md](./CEO_STRATEGY.md) to code/docs in this repo (**v0.7**).

## Section 3 — Legal & trust

| Item | Status |
|------|--------|
| Full legal docs | Templates in `docs/legal/` (counsel review required) |
| AUP + law enforcement | `docs/legal/ACCEPTABLE_USE_POLICY.md`, `LAW_ENFORCEMENT.md` |
| Content blocklist API | `POST /api/v1/admin/content/block` |
| KYC hook | `POST /api/v1/admin/agents/{id}/kyc-verify` |

## Section 4 — Product P0

| Item | Status |
|------|--------|
| Rebuild queue | `rebuild_tasks`, `services/rebuild.py`, CLI `process-rebuild` |
| Customer SLA API | `GET /api/v1/storage/customers/me/sla-dashboard` |
| Proof audit / warnings | `proof_policy.py`, heartbeat `warnings`, auto-suspend |

## Section 4 — P1 Security

| Item | Status |
|------|--------|
| Per-object DEK | `wrapped_dek` on objects, `crypto.encrypt_blob` |
| Agent token rotation | `POST /api/v1/agents/me/rotate-token`, TTL |
| Admin protection | `X-Admin-Key`, IP allowlist, bootstrap disabled in prod |
| S3 blob backend | `BLOB_BACKEND=s3` + optional boto3 |

## Section 4 — P2

| Item | Status |
|------|--------|
| Host web dashboard | `/app/host` (legacy `/host`) |
| Customer onboarding + company IoT UI | `/onboard/customer`, `/app/company` — see [DASHBOARDS.md](./DASHBOARDS.md) |
| Mobile agent | `mobile/` (gated in prod via `ALLOW_MOBILE_HOSTS`) |
| Installers | `scripts/packaging/` |

## Section 5 — Unit economics

| Item | Status |
|------|--------|
| Revenue-linked pool | `revenue_pool.py`, `REVENUE_LINKED_PAYOUTS` |
| Payout cap | `MAX_MONTHLY_PAYOUT_CENTS_PER_AGENT` |
| Score breakdown API | `GET /api/v1/agents/me/score-breakdown` |

## Section 7 — Repo engineering

| Item | Status |
|------|--------|
| APP_ENV dev/staging/prod | `config.app_env` |
| Rate limits | `RateLimitMiddleware` |
| Leadership metrics | `GET /api/v1/admin/metrics` |
| SOC2 mapping | `compliance/SOC2_CONTROL_MAPPING.md` |

## Not automatable here

Organization hiring, insurance, Stripe/Wise KYC, design partner sales, beachhead selection (config: `BEACHHEAD_REGION`, `DESIGN_PARTNER_MODE`).

## v0.4 — engineering backlog (CEO_PENDING Section 4)

| Item | Location |
|------|----------|
| Rebuild background worker | `workers/rebuild_worker.py`, `REBUILD_WORKER_*` |
| Customer SLA UI | `/app/company` + `sla-dashboard` API |
| Proof penalties + audit log | `proof_audit_logs`, `PROOF_FAILURE_PENALTY_CENTS` |
| Agent mTLS hook | `deps/agent_mtls.py`, `PATCH /agents/me/client-cert`, [API_GATEWAY.md](./API_GATEWAY.md) |
| Admin OIDC (JWT) | `deps/admin_auth.py` |
| Postgres + Alembic | `alembic/`, `USE_ALEMBIC_MIGRATIONS` |
| Blob GCS/Azure | `storage_backends.py` |
| KMS AWS | `services/kms.py` |
| Prometheus metrics | `GET /admin/metrics/prometheus` |
| Unit economics API | `GET /admin/unit-economics` |
| Relay metering | `usage_records.relay_bytes`, invoice estimate |
| Stripe webhook stub | `routers/billing.py` |
| CI + pytest | `.github/workflows/ci.yml`, `server/tests/` |
| Agent auto token rotation | `agent/runner.py` |
| Windows agent bundle | `scripts/packaging/build-msi.ps1` |

## v0.5 — completion of partial engineering items

| Item | Location |
|------|----------|
| Prod validation + Alembic boot | `app/startup.py`, [PRODUCTION_TOPOLOGY.md](./PRODUCTION_TOPOLOGY.md) |
| mTLS uvicorn | `scripts/run-server-mtls.*`, `ClientCertMiddleware` |
| KMS GCP/Azure + DEK rewrap | `services/kms.py`, `POST /admin/kms/rewrap-deks` |
| OpenTelemetry | `telemetry_otel.py`, `OTEL_ENABLED` |
| Leadership UI | `/leadership` |
| Installers MSI + Pi image | `build-msi-wix.ps1`, `pi-image/cloud-init.yaml` |
| Mobile FGS + token rotation | `mobile/plugins/`, `foreground.ts`, `heartbeat.ts` |
| Tests ingest + revenue | `tests/test_ingest.py`, `tests/test_revenue.py` |

## v0.6 — Customer & IoT web apps

| Item | Location |
|------|----------|
| Customer self-registration | `POST /api/v1/customers/onboard`, `ENABLE_CUSTOMER_SELF_REGISTRATION` |
| Company console | `server/app/web/app/company/`, `/app/company` |
| Fleet enrollment | `FleetEnrollmentToken`, `CustomerFleetDevice`, `services/fleet.py` |
| Host device UI | `server/app/web/app/host/`, `/app/host` |
| Platform IoT registry | `GET /admin/iot/devices`, `/app/platform` |
| Agent device API | `GET /agents/me/device`, `POST /agents/me/fleet/enroll` |
| Customer router | `routers/customers.py` |
| Tests | `tests/test_onboard.py` (11 tests total in CI) |

## v0.7 — Backlog engineering (billing, security, KYC)

| Item | Location |
|------|----------|
| Stripe billing + webhooks | `services/stripe_billing.py`, `routers/billing.py`, models `CustomerInvoice`, `StripeWebhookEvent` |
| Invoice draft (admin) | `POST /api/v1/billing/admin/customers/{id}/invoice-draft` |
| Customer billing view | `GET /api/v1/billing/customers/me` |
| Dispute hooks | `BillingDispute`, `GET /api/v1/billing/admin/disputes` |
| Stripe Connect onboarding link | `POST /api/v1/agents/me/payout/connect-link` |
| KYC provider (stub) | `services/kyc.py`, `/agents/me/kyc/*` |
| API key rotation + audit | `services/customer_keys.py`, company console Security tab |
| Email verification | `services/email_verify.py`, `/customers/verify-email` |
| Materialized uptime | `agents.uptime_ratio_7d` |
| Tests | `tests/test_billing.py`, `tests/test_customer_security.py` (19 pytest total) |

**Open tasks:** [BACKLOG.md](./BACKLOG.md). **Non-engineering summary:** [CEO_PENDING.md](./CEO_PENDING.md). **OKRs:** [CEO_STRATEGY.md](./CEO_STRATEGY.md) §10. **QA:** [TEST_PLAN.md](./TEST_PLAN.md). **Operator guide:** [DASHBOARDS.md](./DASHBOARDS.md).