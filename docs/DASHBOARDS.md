# Web dashboards

> **Doc 06** · [Document index](./DOCUMENT_INDEX.md)

CrowdStorage serves **three operator experiences** plus onboarding and leadership views. Static apps live under `server/app/web/`; shared styling: `/web/shared/app.css`.

## URLs (default dev: `http://127.0.0.1:8000`)

| URL | Audience | Auth |
|-----|----------|------|
| [/onboard/customer](/onboard/customer) | New B2B customers | None when self-registration enabled |
| [/app/company](/app/company) | Company ops — storage + **IoT fleet** | `X-Api-Key` (stored in browser localStorage) |
| [/app/host](/app/host) | Hosts / edge agents / IoT gateways | Bearer **agent token** |
| [/app/platform](/app/platform) | CrowdStorage platform ops — global device registry | `X-Admin-Key` |
| [/leadership](/leadership) | Executive / supply metrics | `X-Admin-Key` |

**Legacy paths:** `/customer` → `/app/company`, `/host` → `/app/host`.

---

## Customer onboarding

### Web wizard

1. Organization name, contact email, optional first bucket  
2. Accept [Customer Agreement](/legal/customer-agreement)  
3. One-time display of **API key** → opens company console  

### API

```http
POST /api/v1/customers/onboard
Content-Type: application/json

{
  "company_name": "Acme IoT",
  "contact_email": "ops@acme.com",
  "terms_accepted": true,
  "initial_bucket": "iot-archive"
}
```

Response includes `api_key` (shown once) and `customer_id`.

| Env | Meaning |
|-----|---------|
| `ENABLE_CUSTOMER_SELF_REGISTRATION` | `true` to allow `/onboard` + API (default **on** in dev, **off** in production unless set) |
| `ENABLE_CUSTOMER_BOOTSTRAP` | Legacy dev `POST /storage/customers/bootstrap` (name only) |

---

## Company console (IoT & storage)

Tabs in `/app/company`:

| Tab | Function |
|-----|----------|
| **Overview** | Company profile, usage estimate, KPIs |
| **IoT devices** | Enrollment tokens, fleet table (status, region, chunks) |
| **Storage** | Create buckets, SLA object list |

### Customer APIs (`X-Api-Key`)

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/v1/customers/me` | Profile |
| GET | `/api/v1/customers/me/buckets` | List buckets |
| POST | `/api/v1/customers/me/buckets` | Create bucket |
| GET | `/api/v1/customers/me/usage-estimate` | Invoice estimate |
| GET | `/api/v1/storage/customers/me/sla-dashboard` | SLA + rebuild status |
| POST | `/api/v1/customers/me/fleet/enrollment-tokens` | Issue device enroll token |
| GET | `/api/v1/customers/me/fleet/devices` | Enrolled IoT/edge agents |
| DELETE | `/api/v1/customers/me/fleet/devices/{device_id}` | Remove a device from this customer fleet only; provider account is unchanged |

The company console's **Remove** action only unlinks the device from that organization. It does not delete the provider account, wipe its marketplace storage, or change the provider's wallet.

To stop a provider from hosting, open `/app/host` with that device's agent token and choose **Stop hosting and remove device**. This permanently decommissions the provider, wipes its assignments so they can be rebuilt elsewhere, and may forfeit pending credits. Stop the local agent process or Windows service afterward. The same operation is available from the device's agent installation with `python -m agent.cli decommission`.

---

## Host device management

`/app/host` — for people running the Python agent, Pi, or mobile host.

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/v1/agents/me/device` | Device identity, assignments, last heartbeat, fleet link |
| PATCH | `/api/v1/agents/me/storage` | Update `allocated_gb` |
| POST | `/api/v1/agents/me/fleet/enroll` | Join company fleet with enrollment token |
| POST | `/api/v1/agents/me/rotate-token` | Rotate bearer token |
| GET | `/api/v1/agents/me/wallet` | Earnings |

**Fleet flow:** Company creates token → host pastes token in **Join company fleet** → device appears in company IoT table.

CLI/mobile onboarding still uses `POST /api/v1/agents/register`; the web app only needs the saved **agent token**.

---

## Platform IoT registry

`/app/platform` calls:

```http
GET /api/v1/admin/iot/devices
X-Admin-Key: ...
```

Returns all marketplace agents plus `enrolled_to_customer` and nested fleet snapshot when applicable. Use with [API_GATEWAY.md](./API_GATEWAY.md) admin protection in production.

---

## Local test flow

```text
1. run-server
2. /onboard/customer → save API key
3. /app/company → IoT → create enrollment token
4. run-agent onboard + run (or /app/host with token)
5. /app/host → enroll with token
6. /app/company → refresh fleet table
```

Automated: `server/tests/test_onboard.py`.