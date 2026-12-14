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
- Import-ready Postman collection and local environment for endpoint testing.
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

## Start, stop, and check the project

Use Docker Compose for the quickest local demo. Create `.env` once, then add your xAI key to it:

```bash
cp .env.example .env
# Open .env and set XAI_API_KEY to your xAI API key.
```

Start the API and PostgreSQL in the background:

```bash
docker compose up --build -d
```

Check that both containers are running and that the API can reach PostgreSQL:

```bash
docker compose ps
curl -fsS http://localhost:8000/health/live
curl -fsS http://localhost:8000/health/ready
```

Open [Swagger UI](http://localhost:8000/docs) to send requests and see their responses. To watch
API logs while you use the docs:

```bash
docker compose logs -f api
```

Stop the containers when you are finished:

```bash
docker compose down
```

`docker compose down` stops and removes the containers but **keeps the PostgreSQL data volume**.
Do not add `-v` unless you intentionally want to permanently delete the local database contents.
Start the same project again with `docker compose up -d`. To restart just the API,
use `docker compose restart api`.

If you started the API with `make run` instead, stop it with `Ctrl+C`; stop your separately managed
PostgreSQL service using its own controls.

## Try the service

### How to send input and get an answer

The sample rows contain inconsistent channel names, strings/nulls in numeric-looking fields, and
missing data. Submit them to the ingestion endpoint:

```bash
curl -sS http://localhost:8000/campaigns/ingest \
  -H 'Content-Type: application/json' \
  --data-binary @examples/campaigns_raw.json
```

In the default development configuration, the API key header is not required. If you set `API_KEY`
in `.env`, add `-H 'X-API-Key: YOUR_CONFIGURED_API_KEY'` to the request. Never paste the real key
into source code or commit it.

The response contains a batch summary and a result for each submitted row:

```json
{
  "received_count": 4,
  "succeeded_count": 4,
  "failed_count": 0,
  "skipped_count": 0,
  "results": [
    {"row_index": 0, "status": "succeeded", "campaign_id": "returned-uuid"}
  ]
}
```

Copy a `campaign_id` from a successful row to retrieve the full enriched answer. Replace the
placeholder below with that UUID:

```bash
curl -sS http://localhost:8000/campaigns/YOUR_CAMPAIGN_UUID
```

To find a set of enriched campaigns, use the channel and health filters:

```bash
curl -sS 'http://localhost:8000/campaigns?channel=paid_social&min_health_score=50'
```

You can do the same in Swagger UI: open `POST /campaigns/ingest`, choose **Try it out**, paste the
contents of `examples/campaigns_raw.json`, and choose **Execute**. Read the response body there.
Then open `GET /campaigns/{campaign_id}`, paste a returned ID, and execute to see the stored answer.

Each enriched answer includes the original input, normalized channel, inferred objective, concise
description, health score (0–100), and score rationale. The `health_score` measures input/data
quality, not campaign performance. Exact repeated inputs are marked `skipped` and do not create
duplicates.

Health checks:

```bash
curl -sS http://localhost:8000/health/live
curl -sS http://localhost:8000/health/ready
```

The ingest route returns HTTP 200 for a processed batch, including a batch ID and per-row
`succeeded`, `failed`, or `skipped` outcomes. A provider or validation failure for one row does not
discard other successful rows. Invalid request envelopes return HTTP 422.

## Common problems and what to do

| What you see | Why it happens | What to do |
| --- | --- | --- |
| `localhost:8000` does not respond | The API container is stopped or still starting. | Run `docker compose ps`, then `docker compose up --build -d`. Check `docker compose logs -f api` if it does not start. |
| `/health/ready` returns 503 | The API cannot connect to PostgreSQL. | Check `docker compose ps` and `docker compose logs db`; wait for the database health check, then restart the API with `docker compose restart api`. |
| Port 8000 or 5432 is already in use | Another local service owns that port. | Stop the other service or change the host-side port in `docker-compose.yml`, then run `docker compose up -d`. |
| `XAI_API_KEY is not configured` | The `.env` file is missing the provider key, or the API was not restarted after editing it. | Set `XAI_API_KEY` in `.env`, then run `docker compose up -d --force-recreate api`. Do not share the key in logs or Git. |
| Ingest rows say `Grok request failed` | The key/model may not be enabled, the provider may be unavailable, or the request timed out. | Check the key and model access with your xAI account, check connectivity, inspect `docker compose logs api`, and retry. The failed rows are reported without discarding successful rows. |
| Ingest rows say `Grok returned invalid structured output` | The model response did not match the required channel/objective/score schema after bounded retries. | Review the row and model access; try again later. The service deliberately does not invent a fallback answer. |
| A row says `skipped` | The exact same input was already ingested. | Use the returned `campaign_id`; identical data is skipped to prevent duplicates. |
| HTTP 401 | `API_KEY` is configured and the request header is missing or incorrect. | Send the configured value as `X-API-Key`. Do not put the key in a URL. |
| HTTP 422 | The request envelope, row count, filter, or query parameter is invalid. | Send JSON with a `campaigns` array containing 1–500 rows; use the supported channels and score range. |
| HTTP 404 for a campaign | The ID is malformed or does not exist in this database. | Copy the `campaign_id` from a successful ingest result or a list response. |

Use `docker compose logs --tail=100 api` to inspect recent API logs. Never include API keys or
confidential campaign data when sharing logs for help.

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
- [Postman collection and testing guide](docs/postman.md)
- [Team walkthrough and design choices](docs/team-walkthrough.md)

## Conclusion

For a normal demo workflow:

1. Start the stack with `docker compose up --build -d`.
2. Confirm `/health/ready` reports `"status": "ready"`.
3. Submit the sample campaigns to `POST /campaigns/ingest`.
4. Explain the per-row status, then retrieve an answer using its `campaign_id`.
5. Stop the stack with `docker compose down` when done; your local database data remains saved.

The main idea is: **send messy campaign data, get validated structured intelligence, and retrieve
the stored result through the API.** See the [API guide](docs/api.md) for full request/response
details and the [project structure guide](docs/project-structure.md) to explain the code to your team.

## Scope and next production steps

This is a sound backend foundation, not a substitute for deployment-specific production controls.
Before public exposure, deploy behind TLS, use managed secrets and backups, add organization-level
rate limits/observability/alerts, set retention rules for raw campaign data, and configure database
pool sizing and gateway request limits. Large imports should move to a durable queue with status
tracking and back-pressure.
