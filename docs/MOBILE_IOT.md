# Mobile & IoT deployment notes

> **Doc 21** · [Document index](./DOCUMENT_INDEX.md)

## Python agent (today)

Runs on **Windows, Linux, macOS, Raspberry Pi OS** with Python 3.11+.

| Platform | Background strategy |
|----------|----------------------|
| Linux / RPi | `systemd` unit (see `agent/deploy/crowdstorage-agent.service`) |
| Windows | Task Scheduler at logon + restart on failure |
| macOS | `launchd` plist (similar to systemd) |

## Mobile agent (implemented — MVP)

**Location:** `mobile/` (Expo SDK 52, TypeScript).

| Piece | Status |
|-------|--------|
| Onboarding + wallet UI | Done |
| Heartbeats + proofs + chunk download | Done |
| Background fetch (~15 min) | Done (OS limits apply) |
| Android foreground service | Roadmap |
| Rust shared core | Roadmap |

Install: [INSTALLATION.md](./INSTALLATION.md) Part D · [mobile/README.md](../mobile/README.md)

### Mobile production path (next)

1. **Shared core in Rust** (`chunk_store`, encryption) via FFI if needed.
2. **Android:** foreground service + `WorkManager` for reliable heartbeats.
3. **iOS:** `BGProcessingTask` / background `NSURLSession` for large sync.
4. Same REST contract as `agent/agent/client.py`.

## IoT constraints

- Gate speed tests to **once per hour** on cellular/satellite.
- **Reserve disk**: never allocate below 2 GB or 10% free (whichever is larger).
- **NAT traversal**: customer reads may require relay; budget egress in pricing.

## Permissions map

| Permission | Used for |
|------------|----------|
| Storage | Chunk files under app sandbox |
| Network | Heartbeats, throughput samples |
| Location / region | IP geolocation (no GPS required in MVP) |
| Battery | Eligibility scoring on mobile |