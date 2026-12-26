# KMS / HSM integration design

> **Doc 20** · [Document index](./DOCUMENT_INDEX.md)

## Current (v0.3)

- Random **DEK** per object.
- DEK **wrapped** with AES-GCM using `_master_key()` derived from `SECRET_KEY`.
- Agents store **ciphertext shards** only.

## Target

| Layer | Change |
|-------|--------|
| Master key | AWS KMS / GCP KMS / Azure Key Vault CMK |
| Wrap | `WrapKey(DEK)` via KMS API; store ciphertext blob in `storage_objects.wrapped_dek` |
| Unwrap | Control plane only on customer GET |
| Rotation | KMS automatic CMK rotation; re-wrap DEKs in background job |

## Agents

Never receive DEKs. Proof-of-storage operates on ciphertext ranges only.

## Compliance

Supports customer-managed keys (CMK) tier for enterprise_add-on.