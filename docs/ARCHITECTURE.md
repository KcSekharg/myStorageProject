# Architecture

> **Doc 04** · [Document index](./DOCUMENT_INDEX.md)

## Goals

- Aggregate **unused storage** from heterogeneous edge devices into one **logical object store**.
- **Replicate** every object across multiple agents (default **3-of-5 erasure coding** or **3 full copies** for hot tier) without exposing other agents’ identity to end users.
- Pay agents on **scored contribution** (capacity × uptime × bandwidth × region), not naive daily cash-out, to reduce churn abuse.
- Expose **S3-compatible** APIs to customers (prefix of full compatibility in MVP).

## Logical components

```mermaid
flowchart TB
  subgraph customers [Customers]
    API[S3 / REST API]
  end
  subgraph control [Control plane - Server]
    Reg[Agent registry]
    Tel[Telemetry ingest]
    Plc[Placement + replication]
    Led[Ledger / wallet]
    Bill[Billing meter]
  end
  subgraph edge [Edge - Agents]
    A1[Agent A]
    A2[Agent B]
    A3[Agent C]
  end
  API --> Bill
  API --> Plc
  Plc --> A1
  Plc --> A2
  Plc --> A3
  A1 --> Tel
  A2 --> Tel
  A3 --> Tel
  Tel --> Plc
  Tel --> Led
  Reg --> A1
```

## Agent lifecycle

1. **Onboard**: user identity, TOS (min 7-day online window, monthly withdrawal), pick **allocatable GB** ≤ free space minus reserve.
2. **Register**: server issues `agent_id` + `agent_token` (rotate periodically).
3. **Heartbeat** (e.g. every 60s): battery, disk free/allocated, network latency & throughput sample, public IP → region, permission flags.
4. **Assignments**: server pushes chunk descriptors (object key, chunk id, size, expiry, replication group id).
5. **Proof of storage** (future): random read challenges on heartbeat interval.
6. **Decommission**: grace period; replacements re-replicate before credits finalize.

## Data placement

| Input | Use |
|-------|-----|
| Region | Latency for customer, residency, payout multiplier |
| Upload Mbps | Ingest eligibility |
| Uptime score (7d rolling) | Eligibility for paid tier |
| Allocated GB | Weight in placement |

**Rule**: never place two replicas in the same /24 or same `device_fingerprint` family.

## Security (production checklist)

- Customer objects **encrypted** with per-object DEK; agents store ciphertext only.
- Agent auth: mTLS or signed JWT per heartbeat.
- PII minimization: wallet KYC off-core; agents send hardware telemetry only.
- Rate limits and anomaly detection on sudden mass agent drop-off.

## Tech choices (this repo)

| Layer | Choice | Why |
|-------|--------|-----|
| Server | FastAPI + SQLAlchemy + SQLite (dev) | Fast iteration; swap Postgres in prod |
| Agent | Python + asyncio + psutil | Same agent on Win/Linux/macOS/RPi |
| Mobile later | RN + foreground service / WorkManager | Background constraints per OS |

## API surfaces

### Agent API (`/api/v1/agents/...`)

- Register, heartbeat, storage allocation, wallet summary, assignment poll.

### Customer API

| Prefix | Purpose |
|--------|---------|
| `/api/v1/customers/...` | Onboard, profile, buckets, **IoT fleet** enrollment |
| `/api/v1/storage/...` | Buckets (legacy path), put/get objects, SLA dashboard |

Usage meters feed **PRICING.md** billing.

### Web consoles

See [DASHBOARDS.md](./DASHBOARDS.md): onboarding wizard, company IoT console, host device UI, platform registry.

## Replication policy (default)

- **Standard**: 3 replicas, min 2 online for read; rebuild on agent loss.
- **Archive**: 3 ciphertext shards × 5 placements (erasure-oriented layout).
- **Durability target**: 99.999% (design); **rebuild queue** + background worker implemented (`services/rebuild.py`).

## Implemented control-plane flows (v0.6)

| Flow | Endpoint / module |
|------|-------------------|
| Encrypt + place | `ingest_object`, `placement.assign_replicas_for_chunk` |
| Agent pull | `GET /agents/me/assignments/{id}/blob` |
| Proof of storage | `proof_of_storage`, penalties, `proof_audit_logs` |
| Rebuild | `rebuild_tasks`, worker, admin/cron process |
| Customer onboard | `POST /customers/onboard`, `/onboard/customer` |
| IoT fleet | `fleet_enrollment_tokens`, `POST /agents/me/fleet/enroll` |
| Vesting | `POST /admin/ledger/vest-month`, revenue-linked pool |
| Forfeit / leave | decommission, stale-sweep, admin suspend |
| Trust | `trust.recompute_trust_tier`, admin KYC verify |
| Host / ops UI | `/app/host`, `/app/company`, `/app/platform`, `/leadership` |