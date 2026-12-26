# Performance and efficiency notes

> **Doc 19** · [Document index](./DOCUMENT_INDEX.md)

Architectural choices in v0.2.x to keep control-plane and agent overhead low at scale.

## Server

| Area | Optimization |
|------|----------------|
| **DB** | SQLite WAL + `synchronous=NORMAL`; Postgres connection pool (`DB_POOL_SIZE`, `DB_MAX_OVERFLOW`), `pool_pre_ping` |
| **Placement** | Single `GROUP BY` query for agent used bytes (no N+1 per candidate) |
| **Assignments API** | `joinedload` for chunk + object on heartbeat responses |
| **Proof challenges** | No full blob read when issuing; probabilistic issue (`CHALLENGE_ISSUE_PROBABILITY`) |
| **Proof verify** | Batch-fetch challenges with `joinedload` |
| **Blob I/O** | Singleton `get_blob_store()` |
| **Stale sweep** | SQL filter on `last_heartbeat_at` instead of scanning all agents |
| **Heartbeats table** | `HEARTBEAT_RETENTION_DAYS` + `prune-heartbeats` CLI / admin hook |

### Env tuning

```env
DB_POOL_SIZE=5
DB_MAX_OVERFLOW=10
HEARTBEAT_RETENTION_DAYS=14
CHALLENGE_ISSUE_PROBABILITY=0.25
AGENT_OFFLINE_GRACE_MINUTES=30
```

## Agent

| Area | Optimization |
|------|----------------|
| **HTTP** | `httpx.Client` with keep-alive and connection limits |
| **Telemetry** | Cached latency (15m), throughput (6h), geo (24h) in `.agent_state/telemetry_cache.json` |
| **Runner** | Heartbeat work in `asyncio.to_thread` so sleep interval stays accurate |
| **Chunk proofs** | `seek()` + partial read instead of loading whole blob |
| **Manifest** | Write only when assignments change |

### Env tuning

```env
TELEMETRY_LATENCY_INTERVAL_SECONDS=900
TELEMETRY_THROUGHPUT_INTERVAL_SECONDS=21600
TELEMETRY_GEO_INTERVAL_SECONDS=86400
HTTP_MAX_CONNECTIONS=10
```

## Scripts

| Script | Purpose |
|--------|---------|
| `scripts/setup.sh` / `setup.ps1` | Create venvs, install deps, copy `.env` |
| `scripts/run-server.sh` / `run-server.ps1` | Dev or prod uvicorn (`RELOAD=0`, `WORKERS=4`) |
| `scripts/run-agent.sh` / `run-agent.ps1` | Pass-through to `python -m agent.cli` |
| `scripts/ops-cron.sh` | `stale-sweep`, `vest-month`, `prune-heartbeats` |
| `python -m app.cli prune-heartbeats` | Server-side DB prune without HTTP |

## Future (not yet implemented)

- Materialized uptime on `agents` row to avoid counting heartbeats every tick  
- Redis for challenge nonce / rate limits  
- Streaming blob download to agents (range requests)  
- Separate worker process for object ingest / rebuild queue  