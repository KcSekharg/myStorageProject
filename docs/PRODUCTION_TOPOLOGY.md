# Production topology (v0.7)

> **Doc 17** · [Document index](./DOCUMENT_INDEX.md)

Launch sequencing and sign-off: [GO_LIVE_PLAN.md](./GO_LIVE_PLAN.md).

| Layer | Development | Production |
|-------|-------------|------------|
| **APP_ENV** | `development` | `production` |
| **Database** | SQLite | **PostgreSQL** (`DATABASE_URL`) + `alembic upgrade head` on boot |
| **Blobs** | `local` under `data/blobs` | **s3** / **gcs** / **azure** (`BLOB_BACKEND`) |
| **DEK wrap** | `KMS_PROVIDER=local` | **aws** / **gcp** / **azure** |
| **Admin** | Open `X-Admin-Key` | Key + IP allowlist and/or **OIDC JWT** |
| **Agents** | Bearer token | Optional **mTLS** (`AGENT_MTLS_REQUIRED`) |
| **Observability** | `/leadership` UI | Prometheus `/admin/metrics/prometheus` + **OTEL** (`OTEL_ENABLED=true`) |
| **Customer signup** | `/onboard/customer` + `ENABLE_CUSTOMER_SELF_REGISTRATION` | Usually **off**; design partners provisioned via API |
| **Web consoles** | `/app/company`, `/app/host`, `/app/platform` | Same origin as API; HTTPS only |

Startup validates production settings (`app/startup.py`) and refuses SQLite/local blobs.

Operator guide: [DASHBOARDS.md](./DASHBOARDS.md).

Example `.env`:

```env
APP_ENV=production
DATABASE_URL=postgresql+psycopg2://crowd:***@db:5432/crowdstorage
USE_ALEMBIC_MIGRATIONS=true
BLOB_BACKEND=s3
S3_BUCKET=crowdstorage-prod-blobs
KMS_PROVIDER=aws
AWS_KMS_KEY_ID=arn:aws:kms:...
ADMIN_API_KEY=...
OTEL_ENABLED=true
OTEL_EXPORTER_OTLP_ENDPOINT=https://otel-collector:4318/v1/traces
```