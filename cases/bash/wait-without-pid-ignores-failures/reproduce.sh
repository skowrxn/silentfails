#!/usr/bin/env bash
# Usage: reproduce.sh failure|control
set -u
mode=${1:?usage: reproduce.sh failure|control}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work" || exit 1

echo 'first log' > app.log
case $mode in
  failure) ;;
  control) echo 'second log' > worker.log ;;
  *) echo "unknown mode: $mode"; exit 1 ;;
esac

script='gzip -k app.log & gzip -k worker.log & wait'
echo "\$ bash -euo pipefail -c '$script'"
LC_ALL=C bash -euo pipefail -c "$script" 2>&1
echo "[silentfails] exit=$?"
operation=ok
for f in app.log.gz worker.log.gz; do gzip -t "$f" 2>/dev/null || operation=failed; done
echo "[silentfails] operation=$operation"
echo "[silentfails] version=$(bash --version | head -n 1)"
