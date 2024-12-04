# Pulse

Low-latency, real-time ML serving for Orbit's **ranking** and **churn** models.

Pulse is a small FastAPI service (deployed on Cloud Run, `europe-west1`) that:

1. takes a `customer_id` (+ optional request context),
2. fetches online features from the **Orbit feature store**
   (BigQuery dataset `orbit_feature_store`),
3. runs the requested model (TensorFlow `SavedModel`, a couple are PyTorch),
4. returns a score / ranking with low p99 latency.

Models are TensorFlow SavedModels (plus a couple of PyTorch ones) loaded from a
GCS model-registry bucket and cached in-process.

## Layout

```
src/pulse/
  config.py           central settings (env, project, buckets, model names)
  logging_utils.py    structured json logging
  schemas.py          pydantic request/response models
  models/
    registry.py       ModelRegistry: load SavedModel from GCS + cache
    predictor.py      Predictor: preprocess -> predict -> postprocess
  features/
    store.py          online feature fetch from the BQ feature store
  serving.py          TF/torch glue, warmup, uvicorn entrypoint
  routes/
    predict.py        /predict, /predict:batch
    health.py         /healthz, /readyz
  app.py              FastAPI app factory (routers + middleware + lifespan)
```

## Config

Everything env-driven goes through `pulse.config`. The two knobs that matter:

| env var             | meaning                       | default                       |
| ------------------- | ----------------------------- | ----------------------------- |
| `PULSE_ENV`         | `staging` \| `prod`           | `staging`                     |
| `PULSE_GCP_PROJECT` | GCP project id                | derived from `PULSE_ENV`      |
| `PULSE_REGION`      | GCP region                    | `europe-west1`                |
| `PULSE_MODEL_BUCKET`| override model-registry bucket| `gs://pulse-models-<env>`     |

`staging` -> `orbit-data-staging`, `prod` -> `orbit-data-prod`. Staging is the
default so a forgotten env var never serves from prod.

## Running locally

```sh
make install
make run            # uvicorn on :8080, no models loaded unless TF/torch present
```

To actually load models you need the heavy runtimes:

```sh
make install-serving
PULSE_ENV=staging pulse-serve
```

## Models

Served model names are defined in `config.SERVED_MODELS` — currently
`ranking_v3` (TF) and `churn_v2` (TF). The PyTorch experiments live behind a flag.
