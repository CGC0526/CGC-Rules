#!/usr/bin/env bash
set -euo pipefail
test "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)"
test -z "$(git status --porcelain)"
python build/compile.py
python tests/check.py
python tests/audit.py
python -c 'import sys;sys.path.insert(0,"build");import monitor;sys.exit(bool(monitor.monitor()))'
export GIT_AUTHOR_NAME=CGC-Rules GIT_AUTHOR_EMAIL=CGC0526@users.noreply.github.com
export GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL
v=$(cat VERSION)
[[ $v =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
parents=()
if git show-ref --verify --quiet refs/remotes/origin/stable; then
    parents=(-p origin/stable)
    git show origin/stable:manifest.json | python -c 'import sys,json; a=json.load(sys.stdin); b=json.load(open("dist/manifest.json")); assert a["files"].keys()<=b["files"].keys() and a["files"]!=b["files"] and tuple(map(int,a["version"].split(".")))<tuple(map(int,b["version"].split(".")))'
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
git push origin "$obj:refs/tags/v$v"
git push origin "$obj:refs/heads/stable"
python build/verify.py stable
