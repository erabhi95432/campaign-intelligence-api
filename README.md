# Campaign Intelligence API

A backend-only, production-oriented vertical slice for the campaign-data exercise in the supplied
brief: FastAPI + PostgreSQL + xAI Grok. It ingests messy marketing records, normalizes and enriches
each one into a strict typed result, stores successes and failures, and provides filterable reads.

## What is included

- `POST /campaigns/ingest` with row-by-row processing, bounded input sizes, persisted outcomes,
  bounded Grok retries, strict Pydantic validation, and idempotent exact re-ingestion.
- `GET /campaigns` filters for canonical channel and minimum health score, with pagination.
- `GET /campaigns/{id}` for one enriched record.
- PostgreSQL schema and Alembic migration for campaigns, batches, and failed rows.
- Optional `X-API-Key` protection (mandatory along with the Grok key in production mode).
- Liveness/readiness endpoints, Docker Compose, offline tests, and Ruff linting.
- Team-facing architecture, API, operations, and walkthrough documents in [`docs/`](docs/).

This is intentionally a focused backend, not a frontend or an autonomous multi-agent system. The
task is a bounded classification/enrichment call; no unnecessary agent framework or model tools
are exposed.

## Quick start (local Python)

Requires Python 3.11+ and PostgreSQL 15+. Create a database, then:

```bash
python -m venv .venv
source .venv/bin/activate
make install
cp .env.example .env
```

Set `DATABASE_URL` and `XAI_API_KEY` in `.env`, then run:

```bash
make migrate
make run
```

Open [http://localhost:8000/docs](http://localhost:8000/docs). The database can also be started
with Docker Compose:

```bash
cp .env.example .env
# Set XAI_API_KEY in .env
docker compose up --build
```

Compose starts Postgres, applies the migration, and starts the API. Local demo credentials in the
compose file are for development only; replace them outside local development.

## Try the service

The example rows include inconsistent channel names, strings/nulls in numeric-looking fields, and
missing data:

```bash
curl -sS http://localhost:8000/campaigns/ingest \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: YOUR_API_KEY' \
  --data-binary @examples/campaigns_raw.json
```

`X-API-Key` is not required in the default development configuration. Query enriched campaigns:

```bash
curl -sS 'http://localhost:8000/campaigns?channel=paid_social&min_health_score=50' \
  -H 'X-API-Key: YOUR_API_KEY'
```

Health checks:

```bash
curl -sS http://localhost:8000/health/live
curl -sS http://localhost:8000/health/ready
```

The ingest route returns HTTP 200 for a processed batch, including a batch ID and per-row
`succeeded`, `failed`, or `skipped` outcomes. A provider or validation failure for one row does not
discard other successful rows. Invalid request envelopes return HTTP 422.

## Configuration

Copy `.env.example` and set values; see [`docs/operations.md`](docs/operations.md) for all settings.
Important variables:

- `DATABASE_URL`: SQLAlchemy URL, e.g. `postgresql+psycopg://user:pass@host:5432/db`.
- `XAI_API_KEY`: xAI API key. Never hardcode or commit it.
- `XAI_MODEL`: defaults to `grok-3-mini`.
- `XAI_MAX_ATTEMPTS`: defaults to 2; bounded from 1 to 5.
- `API_KEY`: optional outside production; protects campaign routes via `X-API-Key`.
- `APP_ENV=production`: requires `API_KEY` and `XAI_API_KEY`.

## Run quality checks

```bash
make test
make lint
```

Tests use SQLite and a fake Grok adapter; they do not call xAI or require a paid key. For the live
demo, set `XAI_API_KEY` and use the sample request above.

## Project documentation

- [Architecture and data flow](docs/architecture.md)
- [API reference](docs/api.md)
- [Operations and troubleshooting](docs/operations.md)
- [Full project structure guide](docs/project-structure.md)
- [Team walkthrough and design choices](docs/team-walkthrough.md)

## Scope and next production steps

This is a sound backend foundation, not a substitute for deployment-specific production controls.
Before public exposure, deploy behind TLS, use managed secrets and backups, add organization-level
rate limits/observability/alerts, set retention rules for raw campaign data, and configure database
pool sizing and gateway request limits. Large imports should move to a durable queue with status
tracking and back-pressure.
