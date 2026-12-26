# Server deployment guide

> **Doc 16** · [Document index](./DOCUMENT_INDEX.md)

> **First-time install (dev):** see [INSTALLATION.md](./INSTALLATION.md) Part A.  
> This document covers **staging and production** deployment of the CrowdStorage control plane (`server/`). Agents and customers talk to this API over HTTPS.

## What you are deploying

| Component | Purpose |
|-----------|---------|
| FastAPI app (`app.main:app`) | Agent API, customer object API, admin API |
| SQLite (dev) or PostgreSQL (prod) | Registry, wallets, placements, metadata |
| `data/blobs/` (default) | Encrypted chunk blobs until agents pull replicas |

Public URLs agents need:

- **API base**: `https://api.yourdomain.com` (no trailing slash)
- **Health**: `GET /health`
- **OpenAPI** (disable or protect in prod): `GET /docs`

---

## Requirements

| Item | Dev | Production |
|------|-----|------------|
| Python | 3.11–3.13 recommended; 3.14+ needs recent `pydantic` wheels | Same |
| CPU / RAM | 1 vCPU, 1 GB | 2+ vCPU, 2–4 GB+ (scale with agent count) |
| Disk | 10 GB+ | Blob volume sized for staging + replica buffer |
| Database | SQLite file | **PostgreSQL 14+** |
| TLS | Optional | **Required** (reverse proxy) |

---

## 1. Development (local)

```bash
cd server
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` if needed:

```env
DATABASE_URL=sqlite:///./crowdstorage.db
SECRET_KEY=dev-only-change-me
PLATFORM_FEE_RATE=0.25
```

Run:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Verify: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

---

## 2. Production layout (recommended)

```text
/opt/crowdstorage/
  server/           # git checkout or release artifact
    .venv/
    .env            # secrets, not in git
    data/blobs/     # persistent blob store (or mount NFS/object gateway)
  logs/             # optional
```

Use a **dedicated user** (e.g. `crowdstorage`) and restrict `.env` to `chmod 600`.

---

## 3. Environment variables

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Prod yes | `postgresql+psycopg2://user:pass@host:5432/crowdstorage` |
| `SECRET_KEY` | Yes | Encrypts customer blobs at rest; rotate with re-encryption plan |
| `PLATFORM_FEE_RATE` | No | Default `0.25` |
| `BLOB_DIR` | No | Absolute path to blob directory (default `data/blobs` under cwd) |

Example production `.env`:

```env
DATABASE_URL=postgresql+psycopg2://crowd:SECRET@127.0.0.1:5432/crowdstorage
SECRET_KEY=<long-random-string>
PLATFORM_FEE_RATE=0.25
BLOB_DIR=/var/lib/crowdstorage/blobs
```

Add `psycopg2-binary` to your deployment install if using Postgres:

```bash
pip install psycopg2-binary
```

On first deploy, tables are created via `Base.metadata.create_all`; SQLite dev also runs lightweight patches in `app/migrations.py`. For large prod DBs, adopt Alembic later.

---

## 4. Process manager (systemd)

Install app under `/opt/crowdstorage/server` with venv activated in the unit.

Create `/etc/systemd/system/crowdstorage-api.service`:

```ini
[Unit]
Description=CrowdStorage API
After=network-online.target postgresql.service
Wants=network-online.target

[Service]
Type=simple
User=crowdstorage
Group=crowdstorage
WorkingDirectory=/opt/crowdstorage/server
EnvironmentFile=/opt/crowdstorage/server/.env
ExecStart=/opt/crowdstorage/server/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 4
Restart=always
RestartSec=5
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now crowdstorage-api
sudo systemctl status crowdstorage-api
```

Bind **only to localhost** on the app server; expose **443** via nginx/Caddy in front.

---

## 5. Reverse proxy + TLS

### Caddy (simple)

```text
api.yourdomain.com {
    reverse_proxy 127.0.0.1:8000
}
```

### nginx (sketch)

```nginx
server {
    listen 443 ssl http2;
    server_name api.yourdomain.com;

    ssl_certificate     /etc/letsencrypt/live/api.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.yourdomain.com/privkey.pem;

    client_max_body_size 500M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

**Production:** disable public `/docs` or protect with auth; lock down `POST /api/v1/storage/customers/bootstrap`, `POST /api/v1/customers/onboard` (unless `ENABLE_CUSTOMER_SELF_REGISTRATION=true` with rate limits), and `/api/v1/admin/*` (IP allowlist, mTLS, or API gateway). Web consoles: [DASHBOARDS.md](./DASHBOARDS.md).

---

## 6. Scheduled jobs (cron)

| Job | Schedule | Endpoint |
|-----|----------|----------|
| Stale agents | Every 15 min | `POST /api/v1/agents/internal/stale-sweep` |
| Monthly vesting | 1st of month, 00:05 UTC | `POST /api/v1/admin/ledger/vest-month` |

Example crontab on a bastion (replace URL and add auth when you add admin tokens):

```cron
*/15 * * * * curl -fsS -X POST https://api.yourdomain.com/api/v1/agents/internal/stale-sweep
5 0 1 * * curl -fsS -X POST https://api.yourdomain.com/api/v1/admin/ledger/vest-month
```

Prefer an authenticated internal scheduler (Kubernetes CronJob, GitHub Actions self-hosted, etc.) before exposing admin routes on the public internet.

---

## 7. Backups and operations

| Data | Backup |
|------|--------|
| PostgreSQL | Daily logical dump (`pg_dump`) + PITR if required |
| `BLOB_DIR` | Filesystem snapshots or sync to object storage |
| `SECRET_KEY` | Secrets manager; loss = blobs unreadable |

Monitor:

- `GET /health`
- Disk use on `BLOB_DIR`
- 5xx rate, heartbeat ingest lag, count of `offline` agents

---

## 8. Post-deploy smoke test

```bash
# Health
curl -fsS https://api.yourdomain.com/health

# Register test agent (remove after test)
curl -fsS -X POST https://api.yourdomain.com/api/v1/agents/register \
  -H "Content-Type: application/json" \
  -d '{"email":"smoke@yourdomain.com","password":"SmokeTest123!","terms_accepted":true}'

# Bootstrap customer (dev-only endpoint — disable in prod)
curl -fsS -X POST "https://api.yourdomain.com/api/v1/storage/customers/bootstrap?name=Smoke"
```

Point a test agent at `SERVER_URL=https://api.yourdomain.com` (see [AGENT_INSTALL.md](./AGENT_INSTALL.md)).

---

## 9. Checklist before go-live

- [ ] `SECRET_KEY` set from secure random source  
- [ ] PostgreSQL with TLS and least-privilege DB user  
- [ ] HTTPS only; HSTS at edge  
- [ ] Blob directory on durable volume with backups  
- [ ] Admin, bootstrap, and customer onboard routes not publicly open (or rate-limited)  
- [ ] Company/host web apps served over HTTPS only  
- [ ] Cron for `stale-sweep` and `vest-month`  
- [ ] Firewall: 443 public; 8000 and 5432 not public  
- [ ] Legal: terms aligned with [TERMS_OUTLINE.md](./TERMS_OUTLINE.md)  

---

## 10. Giving agents the server URL

After deployment, publish one constant for all hosts:

```text
SERVER_URL=https://api.yourdomain.com
```

Use that value in agent `.env`, installer scripts, and user-facing docs. Full host steps: **[INSTALLATION.md](./INSTALLATION.md)** Part B and **[AGENT_INSTALL.md](./AGENT_INSTALL.md)**.