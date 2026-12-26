#!/usr/bin/env bash
# Usage: reproduce.sh failure|control
set -u
mode=${1:?usage: reproduce.sh failure|control}
work=$(mktemp -d)
server=
trap '[ -z "$server" ] || kill "$server" 2>/dev/null; rm -rf "$work"' EXIT
cd "$work" || exit 1

# Local server: /release.txt is the real file, /broken is a 500, the rest is a 404.
cat > server.py <<'PY'
from http.server import BaseHTTPRequestHandler, HTTPServer

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, body = {"/release.txt": (200, b"release 1.2.3\n"),
                        "/broken": (500, b"internal error\n")}.get(self.path, (404, b"no such page\n"))
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass

server = HTTPServer(("127.0.0.1", 0), Handler)
with open("port.tmp", "w") as f:
    f.write(str(server.server_port))
import os
os.rename("port.tmp", "port")
server.serve_forever()
PY
python3 server.py & server=$!
for _ in $(seq 100); do [ -s port ] && break; sleep 0.1; done
[ -s port ] || { echo "server did not start"; exit 1; }
url="http://127.0.0.1:$(cat port)"

case $mode in
  failure) paths="missing.txt broken" ;;
  control) paths="release.txt" ;;
  *) echo "unknown mode: $mode"; exit 1 ;;
esac

worst=0 operation=ok
for path in $paths; do
  echo "\$ curl -sS -o artifact http://SERVER/$path"
  rm -f artifact
  curl -sS -o artifact "$url/$path"
  code=$?
  [ "$code" -eq 0 ] || worst=$code
  echo "artifact contains: $(cat artifact)"
  [ "$(cat artifact)" = "release 1.2.3" ] || operation=failed
done
echo "[silentfails] exit=$worst"
echo "[silentfails] operation=$operation"
echo "[silentfails] version=$(curl --version | awk 'NR==1 {print $1, $2}')"
