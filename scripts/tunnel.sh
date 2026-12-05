#!/usr/bin/env bash
# Give the running server (port 8100) a public https address, so phones and teammates reach it from anywhere.
# Start scripts/run.sh first, in another terminal. The address works while this script runs.
#   scripts/tunnel.sh                  ngrok: needs a free account, gives one address that stays the same
#   scripts/tunnel.sh --localhost-run  localhost.run over ssh: no account; random address
#   scripts/tunnel.sh --cloudflare     Cloudflare quick tunnel: no account; random address
# On 3 December only ngrok was dependable; see README.md.
set -e
cd "$(dirname "$0")/.."
PORT="${PORT:-8100}"
mkdir -p .tools
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) WIN=1 ;; *) WIN= ;; esac

case "$1" in
  --localhost-run)
    echo "Look for the https://....lhr.life line below. That is the public address."
    exec ssh -o StrictHostKeyChecking=accept-new -o ServerAliveInterval=30 -o ExitOnForwardFailure=yes \
         -R "80:localhost:$PORT" nokey@localhost.run ;;
  --cloudflare)
    BIN=.tools/cloudflared; ASSET=cloudflared-linux-amd64
    [ -n "$WIN" ] && BIN=.tools/cloudflared.exe && ASSET=cloudflared-windows-amd64.exe
    if [ ! -f "$BIN" ]; then
      echo "Downloading cloudflared (once)..."
      curl -L --fail -o "$BIN" "https://github.com/cloudflare/cloudflared/releases/latest/download/$ASSET"
      chmod +x "$BIN"
    fi
    echo "Look for the https://....trycloudflare.com line below. That is the public address."
    exec "$BIN" tunnel --url "http://localhost:$PORT" ;;
esac

# ngrok
BIN=$(command -v ngrok || true)
if [ -z "$BIN" ] && [ -n "$WIN" ]; then
  BIN=.tools/ngrok.exe
  if [ ! -f "$BIN" ]; then
    echo "Downloading ngrok (once)..."
    curl -L --fail -o .tools/ngrok.zip https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-windows-amd64.zip
    (cd .tools && unzip -o -q ngrok.zip && rm ngrok.zip)
  fi
fi
[ -z "$BIN" ] && { echo "Install ngrok first: https://ngrok.com/download"; exit 1; }
if ! "$BIN" config check >/dev/null 2>&1; then
  echo "ngrok has no token yet. Sign up at https://dashboard.ngrok.com, copy your authtoken, then run once:"
  echo "    $BIN config add-authtoken <your token>"
  exit 1
fi
echo "The public address is the 'Forwarding https://...' line. It is also shown at http://localhost:4040"
exec "$BIN" http "$PORT"
