# API gateway — admin SSO and agent mTLS

> **Doc 18** · [Document index](./DOCUMENT_INDEX.md)

## Admin authentication

| Mode | Use when |
|------|----------|
| `X-Admin-Key` | Cron scripts, internal automation |
| OIDC bearer | Human operators via gateway (Okta, Azure AD, etc.) |

Environment:

```env
ADMIN_API_KEY=...
ADMIN_IP_ALLOWLIST=10.0.0.0/8
ADMIN_OIDC_ISSUER=https://login.example.com/
ADMIN_OIDC_AUDIENCE=crowdstorage-admin
ADMIN_OIDC_JWKS_URL=https://login.example.com/.well-known/jwks.json
```

Gateway forwards `Authorization: Bearer <jwt>` to `/api/v1/admin/*`.

## Agent mTLS

### Uvicorn (direct)

```bash
./scripts/run-server-mtls.sh   # SSL_CERTFILE, SSL_KEYFILE, SSL_CA_CERTS, ssl-cert-reqs=2
```

`ClientCertMiddleware` maps the TLS client cert to `X-Client-Cert-SHA256` for agent routes.

### Reverse proxy

Terminates TLS at nginx/Envoy/Caddy and forwards:

```http
X-Client-Cert-SHA256: <hex fingerprint of client cert>
```

Agent registers fingerprint:

```http
PATCH /api/v1/agents/me/client-cert?sha256_fingerprint=<hex>
Authorization: Bearer <agent_token>
```

Set `AGENT_MTLS_REQUIRED=true` in production once hosts enroll certs.

Example nginx snippet:

```nginx
proxy_set_header X-Client-Cert-SHA256 $ssl_client_fingerprint;
```

## Public surface

- Disable `customers/bootstrap` in production (`ENABLE_CUSTOMER_BOOTSTRAP=false`).
- Do not expose `/docs` publicly.
- Rate limits apply globally (`RATE_LIMIT_PER_MINUTE`).