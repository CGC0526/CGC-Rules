#!/usr/bin/env bash
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl --fail --silent --show-error --proto '=https' --proto-redir '=https' --location --retry 3 --max-time 120 'https://github.com/MetaCubeX/mihomo/releases/download/v1.19.35/mihomo-linux-amd64-v1-v1.19.35.gz' -o "$tmp/core.gz"
echo "9380a643f794c115f4ac25ee6a78267e88992290222dea2b3e3523ae5e622ccb  $tmp/core.gz" | sha256sum -c -
gzip -dc "$tmp/core.gz" > "$tmp/mihomo"
chmod 700 "$tmp/mihomo"
# IP-ASN providers need an initialized database even for parser/runtime count tests.
# Use a fixed test dependency; do not let the core silently skip ASN rows after a live download failure.
curl --fail --silent --show-error --proto '=https' --proto-redir '=https' --location --retry 3 --max-time 120 'https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/3fb74e1cd36cfcd3aa11a01ba60a6533899a20c8/GeoLite2-ASN.mmdb' -o "$tmp/ASN.mmdb"
echo "f539e23a2dfedeecfafe85b188fe22e647352dd3760f469d709f3ce2e7f2ea8e  $tmp/ASN.mmdb" | sha256sum -c -
CGC_TEST_ASN_DB="$tmp/ASN.mmdb" python tests/mihomo.py "$tmp/mihomo"
