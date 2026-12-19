#!/usr/bin/env bash
set -euo pipefail
case "${CGC_RELEASE_HOLD:-}" in
  ''|false) ;;
  *) echo '::error::Release is held by CGC_RELEASE_HOLD.'; exit 1 ;;
esac
case "${1:-}" in
  restore|promote) exec python build/promotion.py "$1" ;;
  *) echo 'Usage: build/release.sh {restore|promote}' >&2; exit 2 ;;
esac
