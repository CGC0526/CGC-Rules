#!/usr/bin/env bash
set -euo pipefail
test "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)"
test -z "$(git status --porcelain)"
python build/compile.py
python tests/check.py
python tests/audit.py
python tests/independent.py
node tests/site.cjs
python -c 'import sys;sys.path.insert(0,"build");import monitor;sys.exit(bool(monitor.monitor()))'
export GIT_AUTHOR_NAME=CGC-Rules GIT_AUTHOR_EMAIL=CGC0526@users.noreply.github.com
export GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL
v=$(cat VERSION)
[[ $v =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
parents=()
if git show-ref --verify --quiet refs/remotes/origin/stable; then
    parents=(-p origin/stable)
    mkdir -p .audit
    git show origin/stable:provenance.json > .audit/baseline.json
    git show origin/stable:manifest.json > .audit/prior.json
    python tests/continuity.py --prior .audit/prior.json
    python build/report.py .audit/baseline.json --gate
    git show origin/stable:manifest.json | python -c 'import sys,json; a=json.load(sys.stdin); b=json.load(open("dist/manifest.json")); assert a["files"].keys()<=b["files"].keys() and any(a["files"].get(k)!=v for k,v in b["files"].items() if v.get("client")) and tuple(map(int,a["version"].split(".")))<tuple(map(int,b["version"].split(".")))'
fi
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
