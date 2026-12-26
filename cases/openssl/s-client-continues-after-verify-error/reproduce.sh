#!/bin/sh
# Usage: reproduce.sh failure|control
# POSIX sh on purpose: the pinned image (alpine/openssl) has no bash.
set -u
mode=${1:?usage: reproduce.sh failure|control}
work=$(mktemp -d)
cd "$work" || exit 1
server=
trap '[ -n "$server" ] && kill "$server" 2>/dev/null; cd /; rm -rf "$work"' EXIT
port=44330

# A private CA that the pipeline trusts.
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=silentfails-ca \
  -addext basicConstraints=critical,CA:TRUE -addext keyUsage=critical,keyCertSign \
  -keyout ca.key -out ca.pem >/dev/null 2>&1 || exit 1

case $mode in
  failure)
    # The server was deployed with a self-signed certificate instead of one from the CA.
    openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=localhost \
      -keyout server.key -out server.pem >/dev/null 2>&1 || exit 1 ;;
  control)
    openssl req -newkey rsa:2048 -nodes -subj /CN=localhost \
      -keyout server.key -out server.csr >/dev/null 2>&1 || exit 1
    openssl x509 -req -in server.csr -CA ca.pem -CAkey ca.key -set_serial 1 -days 2 \
      -out server.pem >/dev/null 2>&1 || exit 1 ;;
  *) echo "unknown mode: $mode"; exit 1 ;;
esac

openssl s_server -accept "127.0.0.1:$port" -cert server.pem -key server.key -www -naccept 1 \
  >server.log 2>&1 </dev/null &
server=$!
i=0
until grep -q ACCEPT server.log 2>/dev/null; do
  i=$((i + 1)); [ "$i" -gt 50 ] && { echo "s_server did not start"; cat server.log; exit 1; }
  sleep 0.1
done

script="openssl s_client -connect 127.0.0.1:$port -servername localhost -CAfile ca.pem </dev/null; echo certificate check passed"
echo "\$ sh -eu -c '$script'"
LC_ALL=C sh -eu -c "$script" >client.log 2>&1
code=$?
# The full s_client dump is long; keep the lines that matter.
grep -E '^(depth=|verify |Verify return code|certificate check passed)' client.log | awk '!seen[$0]++'
echo "[silentfails] exit=$code"
operation=ok
openssl verify -CAfile ca.pem server.pem >/dev/null 2>&1 || operation=failed
echo "[silentfails] operation=$operation"
echo "[silentfails] version=$(openssl version | cut -d' ' -f1-2)"
