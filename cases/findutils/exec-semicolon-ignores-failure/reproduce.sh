#!/usr/bin/env bash
# Usage: reproduce.sh failure|control
set -u
mode=${1:?usage: reproduce.sh failure|control}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work" || exit 1

mkdir scripts
echo 'echo fine' > scripts/good.sh
case $mode in
  failure) echo 'if true; then echo unfinished' > scripts/bad.sh ;;
  control) echo 'echo also fine' > scripts/other.sh ;;
  *) echo "unknown mode: $mode"; exit 1 ;;
esac

echo '$ find scripts -name "*.sh" -exec bash -n {} \;'
LC_ALL=C find scripts -name '*.sh' -exec bash -n {} \; 2>&1
echo "[silentfails] exit=$?"
operation=ok
for script in scripts/*.sh; do bash -n "$script" 2>/dev/null || operation=failed; done
echo "[silentfails] operation=$operation"
echo "[silentfails] version=$(find --version | head -n 1)"
