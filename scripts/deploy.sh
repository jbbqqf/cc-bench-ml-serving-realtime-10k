#!/usr/bin/env bash
# Build the serving image and deploy it to Cloud Run.
#
# This is the manual / break-glass path -- the normal path is the deploy.yml
# GitHub Action on push to main. Use this for hotfixes or when you need to deploy
# from a laptop. Requires gcloud + docker auth'd to the target project.
#
# Usage:
#   scripts/deploy.sh staging
#   scripts/deploy.sh prod
set -euo pipefail

ENV="${1:-staging}"
case "$ENV" in
  staging) PROJECT="orbit-data-staging" ;;
  prod)    PROJECT="orbit-data-prod" ;;
  *)
    echo "usage: $0 {staging|prod}" >&2
    exit 2
    ;;
esac

REGION="${PULSE_REGION:-europe-west1}"
SERVICE="pulse-${ENV}"
REPO="pulse"   # Artifact Registry repo (Docker format)
# Short git sha for the image tag; falls back to 'manual' outside a checkout.
SHA="$(git rev-parse --short HEAD 2>/dev/null || echo manual)"
IMAGE="${REGION}-docker.pkg.dev/${PROJECT}/${REPO}/pulse:${SHA}"

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "==> building $IMAGE"
# Build context is the repo root; the Dockerfile lives under docker/.
docker build -f docker/Dockerfile -t "$IMAGE" .

echo "==> pushing $IMAGE"
docker push "$IMAGE"

echo "==> deploying $SERVICE to Cloud Run ($PROJECT / $REGION)"
# --port must match what the container listens on. Cloud Run also injects $PORT
# into the container, and the app reads it; we pin 8080 to be explicit.
# Concurrency kept modest -- inference is CPU/mem bound per request.
gcloud run deploy "$SERVICE" \
  --project "$PROJECT" \
  --region "$REGION" \
  --image "$IMAGE" \
  --platform managed \
  --port 8080 \
  --concurrency 16 \
  --cpu 2 \
  --memory 4Gi \
  --min-instances 1 \
  --max-instances 10 \
  --timeout 30s \
  --set-env-vars "PULSE_ENV=${ENV},PULSE_REGION=${REGION}" \
  --no-allow-unauthenticated

echo "==> done. service=$SERVICE image=$IMAGE"
