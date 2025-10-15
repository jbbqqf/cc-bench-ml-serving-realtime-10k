#!/usr/bin/env bash
# Run Pulse locally with autoreload, the way it boots in the container minus
# gunicorn. Defaults to staging so we never accidentally point at prod features.
#
# Usage:
#   scripts/run_local.sh            # staging, :8080
#   PULSE_ENV=prod scripts/run_local.sh
#   PORT=9090 scripts/run_local.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# staging is the safe default (-> orbit-data-staging). Don't override to prod
# here -- if you need prod features locally, set PULSE_ENV=prod explicitly.
export PULSE_ENV="${PULSE_ENV:-staging}"
export PULSE_LOG_LEVEL="${PULSE_LOG_LEVEL:-DEBUG}"
PORT="${PORT:-8080}"

# Point the model cache somewhere local + gitignored so we don't litter /tmp
# across reboots while iterating.
export PULSE_MODEL_CACHE="${PULSE_MODEL_CACHE:-$ROOT/model_cache}"
mkdir -p "$PULSE_MODEL_CACHE"

# Prefer the venv interpreter if `make install` was run, else system python.
if [[ -x "$ROOT/.venv/bin/uvicorn" ]]; then
  UVICORN="$ROOT/.venv/bin/uvicorn"
else
  UVICORN="$(command -v uvicorn)"
fi

echo "==> pulse local: env=$PULSE_ENV port=$PORT cache=$PULSE_MODEL_CACHE"
echo "    (models only load if tensorflow/torch are installed; see make install-serving)"

# --factory: create_app() is a factory, not a module-level app instance.
# --reload : dev only; never used in the container.
exec "$UVICORN" pulse.app:create_app \
  --factory \
  --reload \
  --host 127.0.0.1 \
  --port "$PORT"
