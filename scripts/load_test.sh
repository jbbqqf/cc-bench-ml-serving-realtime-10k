#!/usr/bin/env bash
# Cheap-and-cheerful load test for /predict. Fires N concurrent batches of
# requests with hey (https://github.com/rakyll/hey) if it's installed, else
# falls back to a curl loop so it at least runs in CI / on a bare box.
#
# Usage:
#   scripts/load_test.sh                       # localhost:8080, 200 reqs
#   scripts/load_test.sh http://host:8080 1000 50
#       arg1 base url, arg2 total requests, arg3 concurrency
set -euo pipefail

BASE_URL="${1:-http://127.0.0.1:8080}"
TOTAL="${2:-200}"
CONCURRENCY="${3:-20}"
MODEL="${PULSE_LOADTEST_MODEL:-ranking_v3}"

# A minimal valid PredictRequest. customer_id is a string; context is free-form.
read -r -d '' PAYLOAD <<JSON || true
{"customer_id": "load-test-cust", "model": "${MODEL}", "context": {"source": "load_test"}, "top_k": 10}
JSON

echo "==> load test ${BASE_URL}/predict  total=${TOTAL} concurrency=${CONCURRENCY} model=${MODEL}"

# Warm path: make sure the service is actually up before we hammer it.
if ! curl -fsS "${BASE_URL}/healthz" >/dev/null; then
  echo "service not healthy at ${BASE_URL}/healthz -- is it running?" >&2
  exit 1
fi

if command -v hey >/dev/null 2>&1; then
  exec hey \
    -n "$TOTAL" \
    -c "$CONCURRENCY" \
    -m POST \
    -T "application/json" \
    -d "$PAYLOAD" \
    "${BASE_URL}/predict"
fi

echo "hey not found -- falling back to a serial curl loop (no concurrency)."
echo "    install hey for real numbers: go install github.com/rakyll/hey@latest"

start=$(date +%s)
ok=0
fail=0
for ((i = 1; i <= TOTAL; i++)); do
  if curl -fsS -X POST \
      -H "content-type: application/json" \
      -d "$PAYLOAD" \
      "${BASE_URL}/predict" >/dev/null; then
    ok=$((ok + 1))
  else
    fail=$((fail + 1))
  fi
done
end=$(date +%s)

elapsed=$((end - start))
echo "==> done in ${elapsed}s  ok=${ok} fail=${fail}"
