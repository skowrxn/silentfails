#!/usr/bin/env bash
# Usage: reproduce.sh failure|control
set -u
mode=${1:?usage: reproduce.sh failure|control}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work" || exit 1
mkdir build dist

case $mode in
  failure) ;;  # the build step produced nothing, so build/app.tar.gz is missing
  control) echo 'artifact' > build/app.tar.gz ;;
  *) echo "unknown mode: $mode"; exit 1 ;;
esac

cat > publish.py <<'PY'
import subprocess
subprocess.run(["cp", "build/app.tar.gz", "dist/"])
print("artifact published")
PY
echo '$ cat publish.py'
cat publish.py
echo '$ python3 publish.py'
LC_ALL=C python3 publish.py 2>&1
echo "[silentfails] exit=$?"
operation=ok
[ -f dist/app.tar.gz ] || operation=failed
echo "[silentfails] operation=$operation"
echo "[silentfails] version=$(python3 --version 2>&1)"
