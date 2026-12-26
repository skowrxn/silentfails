#!/usr/bin/env bash
# Usage: reproduce.sh failure|control
set -u
mode=${1:?usage: reproduce.sh failure|control}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work" || exit 1

case $mode in
  failure) ;;
  control) echo "create table users (id int);" > dump.sql ;;
  *) echo "unknown mode: $mode"; exit 1 ;;
esac

echo '$ cat dump.sql | gzip > backup.sql.gz'
LC_ALL=C bash -c 'cat dump.sql | gzip > backup.sql.gz' 2>&1
echo "[silentfails] exit=$?"
if [ -n "$(gzip -dc backup.sql.gz)" ]; then operation=ok; else operation=failed; fi
echo "[silentfails] operation=$operation"
echo "[silentfails] version=bash $BASH_VERSION"
