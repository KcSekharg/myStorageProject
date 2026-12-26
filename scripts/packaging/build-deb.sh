#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
STAGE="$ROOT/dist/agent-deb"
PKGROOT="$STAGE/crowdstorage-agent_0.5.0_all"
rm -rf "$STAGE"
mkdir -p "$PKGROOT/opt/crowdstorage/agent" "$PKGROOT/etc/systemd/system" "$PKGROOT/DEBIAN"

cp -r "$ROOT/agent/"* "$PKGROOT/opt/crowdstorage/agent/"
cp "$ROOT/agent/deploy/crowdstorage-agent.service" "$PKGROOT/etc/systemd/system/"

cat > "$PKGROOT/DEBIAN/control" <<EOF
Package: crowdstorage-agent
Version: 0.5.0
Section: utils
Priority: optional
Architecture: all
Maintainer: CrowdStorage <support@crowdstorage.local>
Description: CrowdStorage host agent
EOF

dpkg-deb --build "$PKGROOT" "$STAGE/crowdstorage-agent_0.5.0_all.deb"
echo "Built $STAGE/crowdstorage-agent_0.5.0_all.deb"