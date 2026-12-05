#!/usr/bin/env bash
# End-to-end check of a running SMDR Sleuth instance.
#
# Sends simulated SMDR records to the TCP listener, then confirms they come
# back through the web UI's proxied API. Run it against a container or a
# bare-metal install. The check counts calls, so start it against an empty
# database (or note the starting count and compare by hand).
#
# Usage: scripts/smoke_test.sh [host] [tcp_port] [web_port] [count]
#   defaults: 127.0.0.1 5000 5173 5
set -euo pipefail

HOST="${1:-127.0.0.1}"
TCP_PORT="${2:-5000}"
WEB_PORT="${3:-5173}"
COUNT="${4:-5}"
HERE="$(cd "$(dirname "$0")" && pwd)"
CALLS_URL="http://${HOST}:${WEB_PORT}/calls?limit=1000"

fail() { echo "FAIL: $*" >&2; exit 1; }

# Print the number of calls the API returns. Retries for up to 30 seconds,
# because the web UI can answer before the backend has finished starting.
# A proxy error (502) or a non-list body is treated as "not ready".
api_call_count() {
  local body
  for _ in $(seq 1 30); do
    if body=$(curl -sf "$CALLS_URL") && python3 -c '
import json, sys
data = json.loads(sys.argv[1])
sys.exit(0 if isinstance(data, list) else 1)' "$body" 2>/dev/null; then
      python3 -c 'import json, sys; print(len(json.loads(sys.argv[1])))' "$body"
      return 0
    fi
    sleep 1
  done
  return 1
}

echo "1. Web UI serves the app (waiting up to 30 seconds for startup)"
ui_ready=0
for _ in $(seq 1 30); do
  code=$(curl -s -o /dev/null -w '%{http_code}' "http://${HOST}:${WEB_PORT}/" || true)
  if [ "$code" = "200" ]; then ui_ready=1; break; fi
  sleep 1
done
[ "$ui_ready" = "1" ] || fail "UI did not return HTTP 200 (last code: ${code:-none})"

echo "2. API is reachable through the UI"
before=$(api_call_count) || fail "/calls did not return a JSON list within 30 seconds"

echo "3. Sending ${COUNT} simulated records to ${HOST}:${TCP_PORT}"
python3 "${HERE}/smdr_simulator.py" --host "$HOST" --port "$TCP_PORT" --count "$COUNT" \
  --seed "$$" --first-call-id "$(( $(date +%s%N) / 1000 % 1000000000 ))" \
  || fail "could not send records to the TCP listener"
sleep 2

echo "4. Records appear in the UI API"
after=$(api_call_count) || fail "/calls stopped returning a JSON list"
added=$((after - before))
[ "$added" -eq "$COUNT" ] || fail "expected ${COUNT} new calls, found ${added} (before=${before}, after=${after})"

echo "PASS: ${COUNT} records sent and visible through the web UI"
