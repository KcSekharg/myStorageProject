# CrowdStorage Step-by-Step Implementation Roadmap

> **Doc 13** · [Document index](./DOCUMENT_INDEX.md)

**Repository release:** v0.6
**Purpose:** convert the remaining backlog into a buildable, sequenced delivery plan.

This roadmap covers:

1. Live Stripe Billing and Stripe Connect
2. Production deployment
3. KYC provider integration
4. Customer API key rotation
5. SSO/RBAC
6. Branded email verification
7. Redis proof nonces and distributed rate limiting
8. Streaming/range blob downloads
9. SOC 2 readiness and live operational targets

Detailed backlog items remain in [BACKLOG.md](./BACKLOG.md).

---

## Delivery rules

1. Ship and test each phase on staging before production.
2. Do not enable production customer data until P0 payment, legal, and deployment gates pass.
3. Every API change requires:
   - Pydantic request/response validation
   - authorization tests
   - positive and negative pytest cases
   - migration and rollback procedure
   - OpenAPI documentation
   - staging smoke evidence
4. Every new secret belongs in the secret manager, never in source or web storage.
5. Preserve backward compatibility until an explicit migration window.
6. Record each completed step in [CEO_IMPLEMENTATION.md](./CEO_IMPLEMENTATION.md) and close it in [BACKLOG.md](./BACKLOG.md).

---

# Phase 0 - Release foundation

## Step 0.1 - Freeze the production configuration

Complete [PRODUCTION_TOPOLOGY.md](./PRODUCTION_TOPOLOGY.md) with the selected region and providers.

Required decisions:

| Decision | Example |
|----------|---------|
| Cloud provider | AWS, Azure, GCP |
| Database | Managed PostgreSQL |
| Blob storage | S3, GCS, or Azure Blob |
| Master key provider | AWS KMS, GCP KMS, or Azure Key Vault |
| Identity provider | Entra ID, Okta, Google Workspace, or Auth0 |
| Email provider | SES, SendGrid, Postmark, or Azure Communication Services |
| KYC provider | Selected based on jurisdiction |
| Payment provider | Stripe |
| Redis | Managed Redis or equivalent |

Required code checks:

- Production startup rejects SQLite.
- Production startup rejects local blobs.
- Production startup requires a strong `SECRET_KEY`.
- Admin authentication has IP allowlisting and/or OIDC.
- OpenAPI is disabled unless explicitly enabled.

Exit criteria:

- Staging environment boots only through managed PostgreSQL and external storage.
- Secrets are absent from `.env.example`, source control, logs, and test output.

---

# Phase 1 - Live Stripe Billing

**Backlog:** `PAY-001`

## Step 1.1 - Add Stripe configuration

Add Stripe settings:

```env
STRIPE_API_KEY=
STRIPE_WEBHOOK_SECRET=
STRIPE_PUBLISHABLE_KEY=
STRIPE_BILLING_SUCCESS_URL=
STRIPE_BILLING_CANCEL_URL=
STRIPE_API_VERSION=
```

Add `stripe` to production dependencies.

Keep the current `GET /api/v1/billing/status` endpoint.
Change `mode` so it reports `live` only when both API key and webhook secret are usable.

## Step 1.2 - Create billing models

Add persisted models for:

- Customer Stripe account/customer ID
- Billing subscription or invoice draft ID
- Stripe event ID
- Event processing status
- Invoice period
- Usage snapshot
- Failure/retry count

Unique constraints must prevent duplicate Stripe events and duplicate period invoices.

Create an Alembic migration and SQLite test migration coverage.

## Step 1.3 - Implement usage-to-invoice flow

Build this flow:

1. Aggregate usage from `usage_records`.
2. Calculate invoice using `estimate_monthly_invoice_cents`.
3. Create or update a Stripe customer.
4. Create a billing subscription or invoice item.
5. Store provider IDs and billing period before committing.
6. Finalize and send the invoice.

Never calculate usage solely inside the webhook handler.

## Step 1.4 - Implement secure Stripe webhooks

Use raw request bytes and `Stripe-Signature`.

Process only explicitly supported events:

- `checkout.session.completed`
- `invoice.created`
- `invoice.paid`
- `invoice.payment_failed`
- `customer.subscription.updated`
- `customer.subscription.deleted`

For each event:

1. Verify signature.
2. Insert event ID as processed/received.
3. Return success for already processed events.
4. Update only matching internal records.
5. Log provider event ID, type, and processing result.
6. Do not expose secrets or raw card data.

## Step 1.5 - Add customer billing UI

Add a company-console billing section:

- Current usage
- Estimated invoice
- Stripe checkout button
- Subscription status
- Invoice history
- Payment failure state

## Step 1.6 - Stripe tests

Automated:

- Invalid signature returns 400.
- Missing secret returns 503.
- Duplicate event is idempotent.
- Payment success updates status.
- Payment failure leaves a visible status.
- Usage estimate produces a single invoice for a period.
- Stripe package missing causes a controlled 503.

Manual:

- Stripe test card success
- Declined card
- 3DS flow
- Subscription cancellation
- Webhook redelivery

Exit criteria:

- A test customer receives one invoice for the test usage period.
- Duplicate webhook delivery does not duplicate revenue or invoice state.

---

# Phase 2 - Stripe Connect and Host Payouts

**Backlog:** `PAY-002`

## Step 2.1 - Host onboarding

Add host payout account status:

- Not started
- Pending verification
- Restricted
- Verified
- Disabled

Create an authenticated endpoint that creates a Stripe Connect onboarding link.

Store only provider account ID and internal status; never store identity documents.

## Step 2.2 - Connect webhooks

Process these events:

- `account.updated`
- `payout.paid`
- `payout.failed`
- `transfer.created`
- `transfer.failed`

Update host status and payout records idempotently.

## Step 2.3 - Payout execution

Before payout:

1. Confirm host KYC status.
2. Confirm payout account is verified.
3. Confirm vested balance.
4. Confirm payout epoch and revenue pool.
5. Apply fraud and maximum-payout controls.
6. Create a pending payout record.
7. Transfer funds.
8. Mark paid or retryable failure.

Use an idempotency key derived from host ID and payout epoch.

## Step 2.4 - KYC boundary

Do not begin direct payouts until a jurisdiction-specific KYC decision exists.

Exit criteria:

- Sandbox host completes onboarding.
- Sandbox payout reaches the host account.
- Restricted host cannot receive payout.
- Failed payout is visible and retryable.

---

# Phase 3 - KYC Provider Integration

**Backlog:** `ENG-003`

## Step 3.1 - Select provider

Choose a provider for:

- Identity document verification
- Identity selfie/liveness
- Sanctions screening
- Address verification when required
- Regional retention and deletion rules

## Step 3.2 - Create provider abstraction

Add a service interface:

```text
create_verification(subject)
get_verification_status(subject)
verify_webhook(request)
handle_webhook(event)
```

Keep the provider adapter replaceable.

## Step 3.3 - Replace manual admin verification

Preserve the existing admin endpoint temporarily for break-glass use only.

Add:

- Verification request creation
- Verification status
- Provider case reference
- Audit event
- Admin review history
- Secure document deletion policy

Do not store sensitive provider documents in CrowdStorage database tables or blob storage unless explicitly required and encrypted.

## Step 3.4 - Provider webhook handling

- Verify provider signature.
- Idempotently store event ID.
- Update `kyc_verified`.
- Synchronize Stripe Connect restrictions.
- Emit security/audit log entries.
- Prevent unverified accounts from payout.

Exit criteria:

- Successful and denied host flows pass staging.
- Manual override is restricted and audited.

---

# Phase 4 - API Key Rotation and Audit

**Backlog:** `ENG-004`

## Step 4.1 - Add key lifecycle model

Each customer key must track:

- Name
- Hash
- Created at
- Last used at
- Expires at
- Revoked at
- Rotated by actor

Never display or store plaintext keys except at creation.

## Step 4.2 - Implement key rotation

Add endpoints:

```text
GET    /api/v1/customers/me/api-keys
POST   /api/v1/customers/me/api-keys
POST   /api/v1/customers/me/api-keys/{key_id}/rotate
DELETE /api/v1/customers/me/api-keys/{key_id}
```

Rotation behavior:

1. Create replacement key.
2. Give an overlap grace period.
3. Mark old key expired or revoked after overlap.
4. Audit who initiated rotation.
5. Return replacement key once.

## Step 4.3 - Add console UI

Add key list, create, rotate, revoke, expiry, and last-used state.

## Step 4.4 - Tests

- Old key is rejected after grace period.
- Both keys work during overlap.
- Revoked key cannot authenticate.
- Replacement key is shown once.
- Key metadata cannot leak its hash or plaintext.
- Audit events survive key deletion.

---

# Phase 5 - SSO and RBAC

**Backlog:** `ENG-005`

## Step 5.1 - Model organization roles

Create organization users and roles.

Minimum roles:

| Role | Permissions |
|------|-------------|
| Owner | Organization, billing, users, keys, data |
| Admin | Organization configuration, users, fleet, keys |
| Operator | Fleet and storage operations |
| Viewer | Read-only |

## Step 5.2 - Define permission matrix

Examples:

- `fleet.read`
- `fleet.enroll`
- `storage.read`
- `storage.write`
- `billing.read`
- `billing.manage`
- `users.manage`
- `api_keys.manage`

Check permissions server-side; UI hiding is not authorization.

## Step 5.3 - Add identity providers

Add SSO configuration for:

- OIDC authorization code flow
- SAML 2.0 if required by enterprise customer
- Optional SCIM provisioning

Do not add any single identity provider directly to business routers.
Use an identity service abstraction.

## Step 5.4 - Session handling

- Server-issued session or short-lived access token
- Secure HTTP-only cookie in browser
- CSRF protection
- Session revocation
- MFA delegated to IdP
- Last-login and session audit

## Step 5.5 - Migrate API-key users

API-key access remains valid for automation.

Add key scope support:

- Read-only
- Storage
- Fleet
- Billing

Exit criteria:

- Enterprise test tenant completes login with SSO.
- Each role receives exactly the intended authorization.
- Removing a user or group membership removes access promptly.

---

# Phase 6 - Branded Email Verification

**Backlog:** `ENG-006`

## Step 6.1 - Add email provider configuration

```env
EMAIL_PROVIDER=
EMAIL_FROM_ADDRESS=
EMAIL_FROM_NAME=
EMAIL_VERIFICATION_TOKEN_TTL_MINUTES=
EMAIL_VERIFICATION_BASE_URL=
```

Store API credentials in the secret manager.

## Step 6.2 - Add verification model

Track:

- Subject type
- Subject ID
- Email
- Verification token hash
- Sent at
- Expires at
- Verified at

Do not store plaintext verification tokens.

## Step 6.3 - Implement flow

1. Onboarding creates a verification record.
2. Send a signed, short-lived verification link.
3. Link endpoint verifies token hash and expiry.
4. Mark email verified.
5. Allow resend with a rate limit.
6. Prevent sending if the address has changed too often.

## Step 6.4 - Templates

Add branded templates for:

- Email verification
- Password reset if enabled
- Billing invoice
- Payment failure
- Host payout status
- KYC status

Escape all dynamic variables and provide a plain-text alternative.

## Step 6.5 - Tests

- Valid link verifies email.
- Expired link fails.
- Reused link is harmless or rejected consistently.
- Resend is rate limited.
- Email provider failure is observable.
- Secret/provider response is not logged.

---

# Phase 7 - Redis Proof Nonces and Distributed Rate Limiting

**Backlog:** `PERF-002`

## Step 7.1 - Add Redis configuration

```env
REDIS_URL=
REDIS_TLS=true
REDIS_KEY_PREFIX=crowdstorage
```

Add Redis client and connection health checks.

## Step 7.2 - Define proof nonce behavior

Proof challenges must be:

- Unique
- Short-lived
- One-time
- Server-bound
- Observable as issued/verified/replayed/expired

Store nonce state in Redis for active challenges.
Persist summary/audit entries in PostgreSQL.

## Step 7.3 - Implement atomic nonce verification

Use an atomic consume operation:

1. Find nonce key.
2. Confirm challenge belongs to the authenticated agent.
3. Confirm nonce has not expired.
4. Consume it atomically.
5. Verify proof digest.

One verification must consume the nonce exactly once.

## Step 7.4 - Implement distributed rate limiting

Replace process-local counters with Redis sliding-window or fixed-window counters.

Rate limit by identity and route:

- Agent token
- Customer API key
- Admin key
- Public IP
- Combined route/identity fallback

Return standard status and `Retry-After`.

## Step 7.5 - Redis failure policy

Define behavior explicitly:

- Development: fallback to memory only if configured.
- Staging/production: fail closed or degraded mode according to route risk.
- Authentication and proof routes: fail closed.
- Optional analytics routes: may use stale results.

Never silently revert production security controls to in-memory state.

## Step 7.6 - Tests

- Concurrent proof verification accepts only once.
- Expired nonce cannot verify.
- Token and IP identity rate limits distribute across processes.
- Redis unavailable is controlled.
- Redis keys expire.

---

# Phase 8 - Streaming and Range Blob Downloads

**Backlog:** `PERF-003`

## Step 8.1 - Update storage backend interface

Add:

```text
open_stream(object_key, offset, length)
get_object_metadata(object_key)
supports_range()
```

Preserve existing full-download behavior during migration.

## Step 8.2 - Implement range parsing

Support:

- `Range: bytes=start-end`
- `Range: bytes=start-`
- `Range: bytes=-length`

Return:

- `206 Partial Content`
- `Content-Range`
- `Accept-Ranges: bytes`
- Correct `Content-Length`
- `416` for invalid/out-of-range requests

## Step 8.3 - Implement local and cloud streams

Local:

- Open file in binary mode and seek to offset.
- Stream in bounded chunks.
- Clean up file handles after disconnect.

S3/GCS/Azure:

- Use provider range reads.
- Stream provider response to the agent.
- Do not buffer the full object.

## Step 8.4 - Agent download behavior

Update agent/mobile downloads to:

- Resume interrupted downloads.
- Use range requests for missing ranges.
- Verify size and SHA-256 after assembly.
- Avoid overwriting verified local data.

## Step 8.5 - Tests

- Range starts and ends correctly.
- Open-ended ranges return the remaining bytes.
- Suffix ranges work.
- Invalid ranges return 416.
- Download disconnection does not corrupt final file.
- Proxy and CDN preserve range headers.

---

# Phase 9 - Production Deployment

**Backlog:** `OPS-001`

## Step 9.1 - Infrastructure provisioning

Provision:

- Managed PostgreSQL
- External object storage
- KMS key
- Redis
- Container host or VM
- Reverse proxy/load balancer
- DNS/TLS certificates
- Secrets manager
- Metrics and logs
- Backup storage

## Step 9.2 - Database migration

Before rollout:

1. Create PostgreSQL database.
2. Run `alembic upgrade head` in a migration job.
3. Verify migration history.
4. Take backup.
5. Test migration rollback.
6. Start API pods/instances.

## Step 9.3 - Deploy worker separately

Run rebuild and maintenance workers separately from request-serving processes.

Worker controls:

- `REBUILD_WORKER_ENABLED`
- `REBUILD_WORKER_INTERVAL_SECONDS`
- `REBUILD_WORKER_BATCH_SIZE`

Use leader election or uniqueness controls when running replicas.

## Step 9.4 - Deploy with rollback

1. Deploy database migration.
2. Deploy workers.
3. Deploy API.
4. Run readiness checks.
5. Run smoke tests.
6. Route limited traffic.
7. Monitor error, proof, rebuild, and latency metrics.
8. Increase traffic gradually.

Rollback:

- Stop new traffic.
- Roll API version back.
- Stop incompatible workers.
- Restore database backup only if migration is irreversible.

## Step 9.5 - Production smoke

Verify:

- `GET /health`
- TLS certificate
- Admin authentication
- Customer authentication
- Agent authentication
- Blob PUT/GET
- Range download
- Heartbeat
- Proof response
- Rebuild queue
- Prometheus metrics
- OTEL traces
- Cron jobs
- Backup success

Exit criteria:

- Deployment is repeatable.
- Rollback procedure is tested.
- No public bootstrap is enabled.

---

# Phase 10 - SOC 2 and Operational Targets

**Backlog:** `LEG-003`, `GTM-004`, `GTM-006`, `PERF-*`

## Step 10.1 - Evidence inventory

Map existing implementation to [SOC2_CONTROL_MAPPING.md](../compliance/SOC2_CONTROL_MAPPING.md).

Collect evidence for:

- Logical access
- Encryption
- Monitoring
- Incident response
- Change management
- Backup and recovery
- Vendor management
- Workforce security
- Risk assessment

## Step 10.2 - Close control gaps

Required before audit:

- Named system owner
- Access review process
- Security incident runbook
- Backup restore test
- Vulnerability scanning
- Dependency update policy
- Production secrets rotation
- Log retention
- Change approval
- Formal release checklist
- Offboarding procedure

## Step 10.3 - Implement SLO monitoring

Minimum alerts:

| Metric | Target |
|--------|--------|
| API availability | 99.5% design-partner target |
| Agent heartbeat success | Defined after baseline |
| Proof pass rate | >70% sustained |
| Rebuild median | <24 hours |
| Rebuild queue age | Alert when aging beyond target |
| Billing webhook failures | Immediate |
| KYC provider failures | Immediate |
| Backup failure | Immediate |
| Certificate expiry | 30/14/7-day warning |

Add dashboard links and alert ownership.

## Step 10.4 - Operate the live targets

Measure for at least four weeks before producing compliance or SLA claims:

- Availability
- Proof pass rate
- Rebuild median
- Monthly unavailability
- Customer billing incidents
- Payout failures
- Security incidents
- Mean time to detect
- Mean time to recover

## Step 10.5 - SOC 2 audit

Sequence:

1. Readiness review
2. Controls gap remediation
3. External scope selection
4. Type I evidence period
5. Remediation
6. Type II observation period
7. Audit report

Exit criteria:

- Named auditor scope.
- Evidence repository complete.
- Findings remediated or formally accepted.
- Product claims match measured SLOs.

---

# Cross-cutting test and release matrix

Every phase must update [TEST_PLAN.md](./TEST_PLAN.md).

Required test classes:

| Class | Required evidence |
|-------|-------------------|
| Unit | Service logic and validation |
| API | Authentication and authorization |
| Integration | PostgreSQL, Redis, Stripe, KYC, storage, email |
| Webhook | Signature, duplicate event, replay |
| Migration | Upgrade and rollback |
| Load | Heartbeats, range downloads, webhook volume |
| Security | Secret handling, replay, broken authorization |
| Disaster recovery | Restore and rebuild |
| Staging | Full manual release matrix |

Before production, run:

```text
pytest -q
npm test or equivalent mobile CI
TypeScript check
Migration upgrade
Migration rollback
Staging smoke
Security review
Rollback drill
Backup restore drill
```

---

# Recommended implementation order

| Sequence | Phase | Why |
|----------|-------|-----|
| 1 | Production foundation | Prevents unsafe feature rollout |
| 2 | Redis security controls | Protects auth and proof operations |
| 3 | Range downloads | Required for useful mobile/agent performance |
| 4 | API key rotation | Enterprise safety and rotation readiness |
| 5 | Email verification | Customer account trust |
| 6 | Stripe Billing | Revenue collection |
| 7 | KYC + Connect | Host payout capability |
| 8 | SSO/RBAC | Enterprise customer access |
| 9 | Production deployment | Controlled go-live |
| 10 | SOC 2 and live SLO operation | Evidence and enterprise credibility |

---

# Definition of done

A backlog item is not complete until all of the following exist:

- Implemented code
- Database migration
- API or UI change
- Automated tests
- Manual staging procedure
- Monitoring and alerting
- Secrets and configuration documentation
- Rollback procedure
- Security review
- [BACKLOG.md](./BACKLOG.md) status update
- [CEO_IMPLEMENTATION.md](./CEO_IMPLEMENTATION.md) release entry
