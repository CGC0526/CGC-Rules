#!/usr/bin/env bash
set -euo pipefail
test "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)"
test -z "$(git status --porcelain)"
case "${1:-}" in
prepare) python build/compile.py ;;
publish)
    test "$(git rev-parse HEAD)" = "$REVIEWED_SOURCE"
    sha256sum --check .audit/approved.sha256
    ;;
*) echo 'Use the owner-approved release workflow.' >&2; exit 2 ;;
esac
if [[ $1 == prepare ]]; then
python tests/check.py
python tests/audit.py
python tests/independent.py
python tests/bulk.py
python tests/native.py
python tests/compat.py
python tests/networks.py
python tests/region_membership.py
node tests/site.cjs && python tests/site_prepare.py
python -c 'import sys;sys.path.insert(0,"build");import monitor;sys.exit(bool(monitor.monitor()))'
python build/network_watch.py --strict
python build/bulk_watch.py --strict
python build/native_watch.py --strict
python build/compat_watch.py --strict
python build/geox_watch.py --strict
python tests/region_source.py --online
fi
export GIT_AUTHOR_NAME=CGC-Rules GIT_AUTHOR_EMAIL=CGC0526@users.noreply.github.com
export GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL
v=$(cat VERSION)
[[ $v =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
parents=()
if git show-ref --verify --quiet refs/remotes/origin/stable; then
    parents=(-p "$(git rev-parse origin/stable)")
    mkdir -p .audit
    git show origin/stable:provenance.json > .audit/baseline.json
    git show origin/stable:manifest.json > .audit/prior.json
    python tests/continuity.py --prior .audit/prior.json
    python build/report.py .audit/baseline.json --gate
    git show origin/stable:manifest.json | python -c 'import sys,json; a=json.load(sys.stdin); b=json.load(open("dist/manifest.json")); assert a["files"].keys()<=b["files"].keys() and any(a["files"].get(k)!=v for k,v in b["files"].items() if v.get("client") or (v.get("aliasOf") and b["files"].get(v["aliasOf"],{}).get("client") and b["files"][v["aliasOf"]]["sha256"]==v["sha256"] and b["shortPaths"].get(v["aliasOf"])==k)) and tuple(map(int,a["version"].split(".")))<tuple(map(int,b["version"].split(".")))'
fi
if [[ $1 == prepare ]]; then
    mkdir -p .audit
    sha256sum dist/manifest.json > .audit/approved.sha256
    exit 0
fi
git fetch --quiet origin refs/heads/stable
test "$(git rev-parse origin/stable)" = "$(git rev-parse FETCH_HEAD)"
test "$(git rev-parse FETCH_HEAD)" = "${parents[1]}" || exit 1
idx=$(mktemp -d)
trap 'rm -rf "$idx"' EXIT
export GIT_INDEX_FILE="$idx/index"
git --work-tree="$PWD/dist" add -f -A -- .
tree=$(git write-tree)
unset GIT_INDEX_FILE
obj=$(git commit-tree "$tree" "${parents[@]}" -m "CGC Rules $v")
git push origin "$obj:refs/heads/candidate-$v"
python build/verify.py "$obj"
git push origin "$obj:refs/heads/verified-$v"
git push origin "$obj:refs/heads/stable"
for delay in 0 90 240; do
    sleep "$delay"
    if python build/verify.py stable; then
        git push origin "$obj:refs/tags/v$v"
        python build/index.py "$obj"
        python tests/continuity.py --catalog
        gh release create "v$v" --verify-tag --title "CGC Rules $v" --notes "Fixed https://raw.githubusercontent.com/CGC0526/CGC-Rules/$obj/manifest.json" docs/catalog.csv
        exit 0
    fi
done
echo 'Stable readback failed. Keep using the previous Fixed until reviewed.' >&2
exit 1
