#!/usr/bin/env bash
# Usage: reproduce.sh failure|control
set -u
mode=${1:?usage: reproduce.sh failure|control}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work" || exit 1

case $mode in
  failure) echo '{"name": "app", "Version": "1.4.2"}' > package.json ;;
  control) echo '{"name": "app", "version": "1.4.2"}' > package.json ;;
  *) echo "unknown mode: $mode"; exit 1 ;;
esac

script='version=$(jq -r .version package.json); echo "tagging release v$version" > tag.txt; cat tag.txt'
echo "\$ bash -euo pipefail -c '$script'"
LC_ALL=C bash -euo pipefail -c "$script" 2>&1
echo "[silentfails] exit=$?"
operation=ok
grep -qx 'tagging release v1.4.2' tag.txt 2>/dev/null || operation=failed
echo "[silentfails] operation=$operation"
echo "[silentfails] version=$(jq --version)"
