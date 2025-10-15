# syntax=docker/dockerfile:1
#
# Cloud Run service image for Pulse (real-time ML serving).
#
# We run the FastAPI app under gunicorn with uvicorn workers -- gunicorn handles
# process supervision / graceful restarts, uvicorn does the actual ASGI serving.
# The heavy ML runtimes (tensorflow, torch) come from requirements-serving.txt;
# everything imports lazily so the image still builds + boots without GPUs.
#
# Copyright 2024 Orbit ML Platform. Apache-2.0.

FROM python:3.11-slim AS base

# - PYTHONUNBUFFERED so logs flush straight to Cloud Logging
# - PIP_NO_CACHE_DIR keeps the layer small
# - PULSE_ENV defaults to staging; the deploy overrides it to prod per-service
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PULSE_ENV=staging \
    PULSE_MODEL_CACHE=/tmp/pulse-models

# libgomp1 is pulled in by tensorflow/torch wheels at runtime; install it now so
# the first cold model load doesn't blow up on a missing .so. -- omar
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install deps first (better layer caching). gunicorn isn't a runtime dep of the
# package itself -- it's only how we run the container -- so it lives here.
COPY requirements.txt requirements-serving.txt ./
RUN pip install --upgrade pip \
    && pip install -r requirements-serving.txt \
    && pip install "gunicorn>=21.2"

# Now the source + project metadata, then install the package itself.
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-deps -e .

# Cloud Run sends traffic to $PORT (defaults to 8080) and the app's uvicorn
# entrypoint reads the same PORT, so EXPOSE, the gunicorn bind, and the Cloud Run
# contract all line up on 8080. Keep these three in sync if you ever change it.
EXPOSE 8080

# Run as non-root. Cloud Run doesn't require it but it's good hygiene and matches
# our other services.
RUN useradd --create-home --uid 1000 pulse
USER pulse

# gunicorn master + uvicorn workers. We bind 0.0.0.0 so the container is
# reachable; Cloud Run fronts this and terminates TLS. Worker count is small on
# purpose -- model handles are per-process and TF eats memory.
#   --timeout 0       : Cloud Run already enforces request timeouts
#   --graceful-timeout: drain in-flight requests on SIGTERM (scale-down)
CMD ["gunicorn", "pulse.app:create_app", \
     "--factory", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--workers", "2", \
     "--bind", "0.0.0.0:8000", \
     "--timeout", "0", \
     "--graceful-timeout", "30", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]
