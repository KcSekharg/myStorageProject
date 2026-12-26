# SOC 2 control mapping (roadmap)

> **Doc 23** · [Document index](../docs/DOCUMENT_INDEX.md)

| TSC | Implementation in CrowdStorage |
|-----|--------------------------------|
| CC6.1 Logical access | Admin `X-Admin-Key`, IP allowlist, agent token TTL + rotation |
| CC6.6 Encryption | Per-object DEK wrapped with master key; see [KMS_DESIGN.md](../docs/KMS_DESIGN.md) |
| CC7.2 Monitoring | `/api/v1/admin/metrics`, security incidents table |
| CC8.1 Change management | Git, env-based `APP_ENV`, disabled bootstrap in production |
| A1.2 Recovery | Rebuild queue, blob backend abstraction (local/S3) |

Status: **design / partial** — formal audit not performed.