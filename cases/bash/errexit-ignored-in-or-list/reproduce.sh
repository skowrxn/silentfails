#!/usr/bin/env bash
# Usage: reproduce.sh failure|control
set -u
mode=${1:?usage: reproduce.sh failure|control}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work" || exit 1

mkdir dist
case $mode in
  failure) ;;
  control) echo '{"env": "prod"}' > config.json ;;
  *) echo "unknown mode: $mode"; exit 1 ;;
esac

script='build() { cp config.json dist/; echo "build step finished"; }; build || { echo "build failed" >&2; exit 1; }'
echo "\$ bash -euo pipefail -c '$script'"
LC_ALL=C bash -euo pipefail -c "$script" 2>&1
echo "[silentfails] exit=$?"
operation=ok
[ -f dist/config.json ] || operation=failed
echo "[silentfails] operation=$operation"
echo "[silentfails] version=$(bash --version | head -n 1)"
