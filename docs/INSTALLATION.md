# Installation guide — Server and Agent

> **Doc 05** · [Document index](./DOCUMENT_INDEX.md)

Complete steps to install the **CrowdStorage server** (control plane API) and **agent** (host app) on a developer machine or a single host. For production TLS, systemd, and fleet rollout, see the linked guides at the end.

---

## Prerequisites

| Requirement | Server | Agent |
|-------------|--------|--------|
| **Python** | 3.11+ (3.11–3.13 easiest; 3.14 needs recent packages) | Same |
| **Network** | Inbound port for API (default **8000** dev) | Outbound HTTPS to server |
| **Disk** | ~1 GB + blob storage (`data/blobs`) | Free space you allocate + `.agent_state` |
| **OS** | Windows, Linux, macOS | Windows, Linux, macOS, Raspberry Pi |

Clone or unpack the project:

```bash
git clone <your-repo-url> myStorageProject
cd myStorageProject
```

---

## Part A — Install the server

The server provides agent registration, heartbeats, wallets, object storage API, and admin endpoints.

### A1. Automated setup (recommended)

**Windows (PowerShell)** — from project root:

```powershell
.\scripts\setup.ps1
```

**Linux / macOS:**

```bash
chmod +x scripts/*.sh
./scripts/setup.sh
```

This creates `server/.venv`, installs dependencies, and copies `server/.env.example` → `server/.env` if missing.

### A2. Manual setup (alternative)

```bash
cd server
python -m venv .venv
```

Activate the virtual environment:

- **Windows:** `.venv\Scripts\activate`
- **Linux/macOS:** `source .venv/bin/activate`

```bash
pip install -U pip
pip install -r requirements.txt
cp .env.example .env   # Windows: copy .env.example .env
```

### A3. Configure server environment

Edit `server/.env`:

```env
DATABASE_URL=sqlite:///./crowdstorage.db
SECRET_KEY=change-me-to-a-long-random-string
PLATFORM_FEE_RATE=0.25
```

Optional tuning (see [PERFORMANCE.md](./PERFORMANCE.md)):

```env
HEARTBEAT_RETENTION_DAYS=14
CHALLENGE_ISSUE_PROBABILITY=0.25
AGENT_OFFLINE_GRACE_MINUTES=30
```

Production example:

```env
DATABASE_URL=postgresql+psycopg2://user:pass@127.0.0.1:5432/crowdstorage
SECRET_KEY=<from-secrets-manager>
BLOB_DIR=/var/lib/crowdstorage/blobs
```

Install Postgres driver when using PostgreSQL:

```bash
pip install psycopg2-binary
```

### A4. Run the server

**Scripts (from project root):**

```powershell
# Windows
.\scripts\run-server.ps1
```

```bash
# Linux / macOS — development (auto-reload)
./scripts/run-server.sh

# Production-style (no reload, multiple workers)
RELOAD=0 WORKERS=4 HOST=0.0.0.0 ./scripts/run-server.sh
```

**Manual:**

```bash
cd server
source .venv/bin/activate   # or Windows activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### A5. Verify server

| Check | URL / command |
|-------|----------------|
| Health | http://127.0.0.1:8000/health |
| API docs | http://127.0.0.1:8000/docs |

Example:

```bash
curl http://127.0.0.1:8000/health
```

### A6. Optional — create a test customer (development)

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/storage/customers/bootstrap?name=DevLab"
```

Save the returned `api_key` for storage API calls. **Disable this endpoint in production.**

### A7. Optional — maintenance CLI

From `server/` with venv active:

```bash
python -m app.cli prune-heartbeats
```

Cron-style jobs (set `BASE_URL` to your API):

```bash
BASE_URL=http://127.0.0.1:8000 ./scripts/ops-cron.sh stale-sweep
BASE_URL=http://127.0.0.1:8000 ./scripts/ops-cron.sh vest-month
```

---

## Part B — Install the agent

The agent runs on a **host device**, reports telemetry, downloads encrypted replicas, and earns wallet credits. Install the **server first** and note its URL.

### B1. Automated setup

If you already ran `setup.ps1` or `setup.sh`, the agent venv is ready. Otherwise run the setup script again from project root (it configures both server and agent).

### B2. Manual setup (alternative)

```bash
cd agent
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -U pip
pip install -r requirements.txt
cp .env.example .env
```

### B3. Configure agent environment

Edit `agent/.env`:

**Local development** (server on same machine):

```env
SERVER_URL=http://127.0.0.1:8000
HEARTBEAT_INTERVAL_SECONDS=60
STATE_DIR=.agent_state
```

**Remote / production server:**

```env
SERVER_URL=https://api.yourdomain.com
HEARTBEAT_INTERVAL_SECONDS=60
STATE_DIR=.agent_state
```

Use **HTTPS** and **no trailing slash** on `SERVER_URL`.

Telemetry cache (reduces bandwidth; optional overrides):

```env
TELEMETRY_LATENCY_INTERVAL_SECONDS=900
TELEMETRY_THROUGHPUT_INTERVAL_SECONDS=21600
TELEMETRY_GEO_INTERVAL_SECONDS=86400
```

### B4. Onboard (once per device)

Links the device to an account and sets how many GB to share.

**Scripts (from project root):**

```powershell
.\scripts\run-agent.ps1 onboard --email you@example.com --allocate-gb 50
```

```bash
./scripts/run-agent.sh onboard --email you@example.com --allocate-gb 50
```

You will be prompted for a **password** (min 8 characters) if not passed via `--password`.

**Manual:**

```bash
cd agent
source .venv/bin/activate
python -m agent.cli onboard --email you@example.com --password "YourSecurePass123" --allocate-gb 50
```

Flags:

| Flag | Meaning |
|------|---------|
| `--allocate-gb` | Cap of storage to offer (must be ≤ free disk) |
| `--no-network` | Skip speed tests (not recommended) |
| `--no-location` | Skip IP-based region |

Credentials are stored in `agent/.agent_state/credentials.json` — **keep private**.

### B5. Run the agent

**Foreground (testing):**

```powershell
.\scripts\run-agent.ps1 run
```

```bash
./scripts/run-agent.sh run
```

**Manual:** `python -m agent.cli run`

Leave this terminal open, or configure background start (below).

### B6. Check status and wallet

```bash
./scripts/run-agent.sh status
```

### B7. Run agent at startup (background)

| OS | Guide |
|----|--------|
| Linux / Raspberry Pi | [AGENT_INSTALL.md](./AGENT_INSTALL.md) — systemd unit in `agent/deploy/crowdstorage-agent.service` |
| Windows | [AGENT_INSTALL.md](./AGENT_INSTALL.md) — Task Scheduler |
| macOS | [AGENT_INSTALL.md](./AGENT_INSTALL.md) — launchd outline |

Ensure `SERVER_URL` in `agent/.env` (or `EnvironmentFile` in systemd) points to your live API.

### B8. Stop / leave the network

```bash
./scripts/run-agent.sh decommission
```

Unvested credits may be forfeited per [TERMS_OUTLINE.md](./TERMS_OUTLINE.md).

---

## Part D — Mobile agent (iOS / Android)

Expo app in `mobile/` — same server APIs as the Python agent.

### D1. Requirements

- Node.js 18+
- Server reachable from the phone (`HOST=0.0.0.0` when running locally)
- [Expo Go](https://expo.dev/go) or a dev build

### D2. Install and configure

```bash
cd mobile
npm install
cp .env.example .env
```

Set your machine LAN IP (not `127.0.0.1`):

```env
EXPO_PUBLIC_SERVER_URL=http://192.168.1.100:8000
```

### D3. Run

From project root:

```powershell
.\scripts\run-mobile.ps1
```

```bash
chmod +x scripts/run-mobile.sh
./scripts/run-mobile.sh
```

Or `cd mobile && npm start` — scan QR with Expo Go.

### D4. In-app setup

1. Open app → **Setup** (email, password, GB, accept terms)  
2. **Dashboard** — wallet, heartbeats, pull-to-refresh  
3. **Stop hosting** — decommission  

Details: [mobile/README.md](../mobile/README.md).

---

## Part C — End-to-end local test

1. Start **server**: `./scripts/run-server.sh` or `run-server.ps1`
2. **Customer**: http://127.0.0.1:8000/onboard/customer → save API key → http://127.0.0.1:8000/app/company
3. **Onboard agent**: `./scripts/run-agent.sh onboard --email host@example.com --allocate-gb 10`
4. **Run agent**: `./scripts/run-agent.sh run` (second terminal) — or connect token at http://127.0.0.1:8000/app/host
5. **Fleet (optional)**: Company console → IoT → enrollment token → host app → Enroll
6. Open http://127.0.0.1:8000/docs — confirm heartbeat traffic; upload object via OpenAPI or storage API

See [DASHBOARDS.md](./DASHBOARDS.md) for all web URLs.

### Environment for customer signup (dev)

```env
# server/.env — self-registration on by default in development
ENABLE_CUSTOMER_SELF_REGISTRATION=true
```

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `pip` / `pydantic` build fails on Python 3.14 | Use Python 3.12/3.13 or upgrade: `pip install "pydantic>=2.12"` |
| Agent `Connection refused` | Server running? Correct `SERVER_URL`? Firewall allows outbound 443/8000? |
| `401 Invalid agent token` | Re-onboard only if policy allows; restore `.agent_state/credentials.json` from backup |
| `409 Email already registered` | Use another email or use existing token |
| Server port in use | Change `PORT=8001` when running script, or stop other process on 8000 |
| Registration / wallet DB errors | Delete dev DB `server/crowdstorage.db` and restart (dev only) |
| Mobile cannot reach server | Use LAN IP in `EXPO_PUBLIC_SERVER_URL`; server on `0.0.0.0:8000` |

---

## Installation order summary

```text
1. setup.ps1 / setup.sh
2. Edit server/.env → run-server
3. Verify /health
4. Edit agent/.env (SERVER_URL)
5. run-agent onboard
6. run-agent run  (+ systemd/Task Scheduler for production hosts)
```

---

## Part E — Web dashboards (no extra install)

Served by the same FastAPI process once the server is running:

| URL | Use |
|-----|-----|
| `/onboard/customer` | B2B signup |
| `/app/company` | Storage + IoT fleet (API key) |
| `/app/host` | Host device management (agent token) |
| `/app/platform` | Platform-wide IoT list (admin key) |

Details: [DASHBOARDS.md](./DASHBOARDS.md).

---

## Further reading

| Document | Content |
|----------|---------|
| [DASHBOARDS.md](./DASHBOARDS.md) | Customer onboarding, company/host/platform web apps |
| [SERVER_DEPLOYMENT.md](./SERVER_DEPLOYMENT.md) | Production: TLS, nginx/Caddy, systemd, backups, go-live |
| [AGENT_INSTALL.md](./AGENT_INSTALL.md) | Host messaging, fleet deploy, permissions, user email template |
| [PERFORMANCE.md](./PERFORMANCE.md) | Tuning env vars and efficiency |
| [AGENT_INSTALL.md](./AGENT_INSTALL.md) + `scripts/ops-cron.sh` | Scheduled vesting and stale-agent sweeps |