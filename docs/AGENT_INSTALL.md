# Agent installation — guide for hosts (client devices)

> **Doc 07** · [Document index](./DOCUMENT_INDEX.md)

> **Step-by-step install (server + agent):** [INSTALLATION.md](./INSTALLATION.md) Part B.

Use this document **internally** for runbooks and **externally** (edited) as instructions you send to people who share storage on their devices.

**Audience:** laptop owners, home NAS / Raspberry Pi users, small office PCs, and (later) mobile apps.

**They need:**

1. A device with stable internet and free disk space  
2. Your deployed API URL (`SERVER_URL`)  
3. One-time onboarding (email, password, GB to share)  
4. The agent running in the background  

---

## Supported platforms (current)

| Platform | Status | Background run |
|----------|--------|----------------|
| Windows 10/11 | Supported | Task Scheduler |
| Linux (amd64/arm64) | Supported | systemd |
| Raspberry Pi OS | Supported | systemd |
| macOS | Supported | launchd (manual setup) |
| Android / iOS | **MVP** (Expo) | [INSTALLATION.md](./INSTALLATION.md) Part D, `mobile/` |

**Python:** 3.11 or newer on the device (or ship a bundled runtime in a future installer).

---

## What to tell users (short message)

Copy and replace placeholders:

```text
Subject: Install the [YourBrand] Storage Host app

Earn credits by sharing unused disk space with [YourBrand].

1. Download the host software: [DOWNLOAD_LINK or git clone URL]
2. Set server address: SERVER_URL=https://api.yourdomain.com
3. Run setup once with your email and choose how many GB to share (leave at least 10% disk free).
4. Keep the app running in the background and stay online — credits vest after 7 days of uptime; payouts are monthly.

Terms: device must stay online to earn; removing the app may forfeit unvested balance.
Full terms: [TERMS_URL]
Support: [SUPPORT_EMAIL]
```

---

## Standard install (Python — all desktop / Pi)

### Step 1 — Get the agent code

Option A — git:

```bash
git clone <your-repo-url> mystorage
cd mystorage/agent
```

Option B — zip from your release page; extract `agent/` folder.

### Step 2 — Python environment

```bash
cd agent
python -m venv .venv
```

**Windows (PowerShell):**

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

**Linux / macOS / Pi:**

```bash
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### Step 3 — Point at your server

Edit `agent/.env`:

```env
SERVER_URL=https://api.yourdomain.com
HEARTBEAT_INTERVAL_SECONDS=60
STATE_DIR=.agent_state
```

Use **HTTPS** in production. Do not use `http://` except on localhost for dev.

### Step 4 — Onboard (once per device)

```bash
python -m agent.cli onboard --email user@example.com --allocate-gb 50
```

Interactive prompts will suggest a safe GB amount from free disk space.

**Web alternative:** After CLI onboard, open `https://api.yourdomain.com/app/host`, paste the **agent token** from `.agent_state/credentials.json`, manage allocation and wallet. If the customer gave you an **enrollment token**, use **Join company fleet** in the same UI ([DASHBOARDS.md](./DASHBOARDS.md)).

- `--no-network` — skip speed tests (not recommended)  
- `--no-location` — skip IP-based region (reduces payout accuracy)  

Credentials save to `.agent_state/credentials.json` — **treat as a secret**; do not share or commit to git.

### Step 5 — Run the agent

Foreground (testing):

```bash
python -m agent.cli run
```

Check status:

```bash
python -m agent.cli status
```

Leave network / stop earning:

```bash
python -m agent.cli decommission
```

---

## Run at boot (recommended)

### Linux / Raspberry Pi — systemd

1. Copy project to e.g. `/opt/crowdstorage/agent`  
2. Adjust paths in `agent/deploy/crowdstorage-agent.service`  
3. Set `Environment=SERVER_URL=https://api.yourdomain.com`  

```bash
sudo cp agent/deploy/crowdstorage-agent.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now crowdstorage-agent
sudo journalctl -u crowdstorage-agent -f
```

### Windows — Task Scheduler

1. Install agent under `C:\Program Files\YourBrand\agent` with venv and `.env`  
2. Create task: **At log on**, run whether user is logged on or not  
3. Action:

   - Program: `C:\Program Files\YourBrand\agent\.venv\Scripts\python.exe`  
   - Arguments: `-m agent.cli run`  
   - Start in: `C:\Program Files\YourBrand\agent`  

4. Settings: restart on failure every 5 minutes  

Optional one-liner for IT (run as admin, paths adjusted):

```powershell
$action = New-ScheduledTaskAction -Execute "C:\CrowdStorage\agent\.venv\Scripts\python.exe" -Argument "-m agent.cli run" -WorkingDirectory "C:\CrowdStorage\agent"
$trigger = New-ScheduledTaskTrigger -AtLogOn
Register-ScheduledTask -TaskName "CrowdStorageAgent" -Action $action -Trigger $trigger -RunLevel Highest
```

### macOS — launchd (outline)

1. Plist `~/Library/LaunchAgents/com.yourbrand.crowdstorage.plist`  
2. `ProgramArguments`: venv python, `-m`, `agent.cli`, `run`  
3. `WorkingDirectory`: agent folder  
4. `RunAtLoad` true, `KeepAlive` true  

```bash
launchctl load ~/Library/LaunchAgents/com.yourbrand.crowdstorage.plist
```

---

## Permissions users should allow

Explain in your UI or email:

| Permission | Why |
|------------|-----|
| Disk space | Store encrypted copies of customer data you allocate |
| Network | Heartbeats, download replicas, proof-of-storage |
| Region (via IP) | Payout and placement by geography — GPS not required |
| Background run | Earnings require the agent to stay online |

On **mobile** (future), prefer **Wi‑Fi and charging** for large transfers; payouts already favor Wi‑Fi/charging in scoring.

---

## Allocation guidance (give to users)

```text
- Share only unused space; keep at least 10% of the drive free.
- Typical home: 50–500 GB depending on disk size.
- Do not allocate more than reported "free" space during setup.
- Laptop: plug in and use Wi‑Fi when possible for best earnings.
```

---

## Troubleshooting (support script)

| Symptom | Check |
|---------|--------|
| `Connection refused` | `SERVER_URL` correct? HTTPS? Firewall allows outbound 443? |
| `401 Invalid agent token` | Re-onboard only if account policy allows; else restore `.agent_state/credentials.json` from backup |
| No earnings | Need **7 days** uptime before qualification; see wallet `pending` vs `vested` |
| `403 Agent decommissioned` | User ran `decommission`; register new agent if policy allows |
| High disk use | Reduce allocation: patch storage via API or re-onboard with lower GB |

Server-side: `GET /api/v1/admin/agents`, `GET /api/v1/admin/telemetry/latest` (protect admin routes).

---

## IT / fleet deployment (many devices)

1. Build a **golden image** or script that installs Python deps + `.env` with `SERVER_URL`  
2. On first boot, run **onboard** with a unique email per device or per user  
3. Install **systemd** / Task Scheduler as above  
4. Monitor: agents appear in admin agent list with heartbeats  

For automated registration, add your own signup portal later; MVP uses CLI onboard only.

---

## Security reminders for hosts

- Do not commit `.agent_state/` or `.env` to git  
- Disk holds **encrypted** shards only — not readable customer files  
- Removing the agent triggers **re-replication** elsewhere; unvested credits may be forfeited per terms  

---

## Operator quick reference

| You deploy | Document |
|------------|----------|
| API server | [SERVER_DEPLOYMENT.md](./SERVER_DEPLOYMENT.md) |
| Tell users `SERVER_URL` | This file, “What to tell users” |
| Architecture / payouts | [ARCHITECTURE.md](./ARCHITECTURE.md), [PRICING.md](./PRICING.md) |
| Legal outline | [TERMS_OUTLINE.md](./TERMS_OUTLINE.md) |