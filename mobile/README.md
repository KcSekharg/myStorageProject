# CrowdStorage mobile agent (iOS / Android)

Expo (React Native) host app — same REST API as the Python agent (`/api/v1/agents/...`).

## Features

- Onboarding (email, password, GB allocation, terms)
- Secure token storage (`expo-secure-store`)
- Telemetry: battery, disk, Wi‑Fi/cellular, region via IP
- Heartbeats + proof-of-storage + chunk download (Wi‑Fi gated by default)
- Foreground heartbeat loop + **background fetch** (~15 min minimum, OS-dependent)
- **Production Android:** a native foreground service (persistent notification) is still on the roadmap; Expo cannot match desktop-grade uptime until a dev build adds `react-native-background-actions` or a small Kotlin module.
- Wallet dashboard, decommission
- Enroll into a **company IoT fleet** via enrollment token (same API as `/app/host` on the server — see [docs/DASHBOARDS.md](../docs/DASHBOARDS.md))

## Requirements

- Node.js 18+
- npm or yarn
- [Expo Go](https://expo.dev/go) on a device, or Android Studio / Xcode for dev builds
- CrowdStorage **server** reachable from the phone (see below)

## Install

```bash
cd mobile
npm install
cp .env.example .env
```

Edit `.env`:

```env
EXPO_PUBLIC_SERVER_URL=http://192.168.1.100:8000
```

Use your computer’s **LAN IP**, not `127.0.0.1`, when testing on a physical device.

Run API on all interfaces:

```bash
HOST=0.0.0.0 ./scripts/run-server.sh
```

## Run

```bash
npm start
```

Then press `a` (Android) or `i` (iOS simulator), or scan the QR code with Expo Go.

From project root:

```powershell
.\scripts\run-mobile.ps1
```

```bash
./scripts/run-mobile.sh
```

## Production builds

```bash
npx expo prebuild
npx expo run:android
npx expo run:ios
```

For store release, configure signing, disable `usesCleartextTraffic`, and use `https://` for `EXPO_PUBLIC_SERVER_URL`.

## Limitations (MVP)

- iOS/Android may **suspend** the app; background fetch is not as reliable as desktop systemd
- Large chunk downloads should stay on **Wi‑Fi** (`wifiOnlyDownloads` in `src/config.ts`)
- No full foreground service on Android yet (add in native module for production)

See [docs/MOBILE_IOT.md](../docs/MOBILE_IOT.md) and [docs/INSTALLATION.md](../docs/INSTALLATION.md) Part D.