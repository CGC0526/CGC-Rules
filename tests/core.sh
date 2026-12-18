#!/usr/bin/env bash
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl --fail --silent --show-error --proto '=https' --proto-redir '=https' --location --retry 3 --max-time 120 'https://github.com/MetaCubeX/mihomo/releases/download/v1.19.35/mihomo-linux-amd64-v1-v1.19.35.gz' -o "$tmp/core.gz"
echo "9380a643f794c115f4ac25ee6a78267e88992290222dea2b3e3523ae5e622ccb  $tmp/core.gz" | sha256sum -c -
gzip -dc "$tmp/core.gz" > "$tmp/mihomo"
chmod 700 "$tmp/mihomo"
python tests/mihomo.py "$tmp/mihomo"
