#!/usr/bin/env bash
# Usage: reproduce.sh failure|control
set -u
mode=${1:?usage: reproduce.sh failure|control}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work" || exit 1

cat > release.sh <<'SH'
set -euo pipefail
release() {
  local version=$(cat VERSION)
  echo "releasing version '$version'"
}
release
SH

case $mode in
  failure) ;;
  control) echo "1.2.3" > VERSION ;;
  *) echo "unknown mode: $mode"; exit 1 ;;
esac

echo '$ bash release.sh'
output=$(LC_ALL=C bash release.sh 2>&1)
code=$?
echo "$output"
echo "[silentfails] exit=$code"
case $output in *"releasing version '1.2.3'"*) operation=ok ;; *) operation=failed ;; esac
echo "[silentfails] operation=$operation"
echo "[silentfails] version=bash $BASH_VERSION"
