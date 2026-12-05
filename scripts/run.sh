#!/usr/bin/env bash
# Start the Concorde server on port 8100, reachable from a phone on the same network.
#   scripts/run.sh --mock    fixtures only (backend/v1/mock.py)
#   scripts/run.sh           the real server, once backend/v1/main.py exists; until then, the mock
set -e
cd "$(dirname "$0")/.."

if [ ! -d .venv ]; then
  (py -3.12 -m venv .venv 2>/dev/null || python3 -m venv .venv || python -m venv .venv)
fi
PY=.venv/Scripts/python
[ -x "$PY" ] || PY=.venv/bin/python
"$PY" -m pip install -q -r requirements.txt

APP=backend.v1.main:app
if [ "$1" = "--mock" ] || [ ! -f backend/v1/main.py ]; then
  APP=backend.v1.mock:app
  echo "Starting the MOCK server (fixtures only)."
fi
echo "Phone on the same hotspot: http://<this laptop's IP>:8100"
# no access log: it would print each phone's IP address and the time of every request, ratings included
exec "$PY" -m uvicorn "$APP" --host 0.0.0.0 --port "${PORT:-8100}" --no-access-log
