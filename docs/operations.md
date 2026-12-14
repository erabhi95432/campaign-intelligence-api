# Operations and troubleshooting

## Required configuration

| Variable | Purpose | Default |
| --- | --- | --- |
| `DATABASE_URL` | SQLAlchemy PostgreSQL connection string | Local Postgres URL |
| `XAI_API_KEY` | Secret key for xAI | Empty; ingestion reports a row failure |
| `XAI_MODEL` | xAI model identifier | `grok-3-mini` |
| `XAI_BASE_URL` | xAI OpenAI-compatible endpoint | `https://api.x.ai/v1` |
| `XAI_TIMEOUT_SECONDS` | Per-request timeout (1–120 seconds) | `30` |
| `XAI_MAX_ATTEMPTS` | Bounded attempts (1–5) | `2` |
| `API_KEY` | Optional shared API key, passed as `X-API-Key` | Empty in development |
| `APP_ENV` | Environment mode | `development` |
| `LOG_LEVEL` | Python root log level | `INFO` |

In production, both `API_KEY` and `XAI_API_KEY` are required at application startup. Never commit
`.env` or paste a live secret into a ticket or source file.

## Local commands

- `make install` — editable install with test/lint dependencies.
- `make test` — offline tests (SQLite + fake Grok; no paid API calls).
- `make lint` — Ruff.
- `make migrate` — apply Alembic migrations.
- `make run` — local reload server.
- `docker compose up --build` — PostgreSQL and API; create `.env` first.

## Common failures

- **`XAI_API_KEY is not configured`**: set `XAI_API_KEY` in the environment or local `.env` file.
- **Grok request failure**: check xAI key/model access, outbound network, provider status, and timeout.
  The row is reported failed after the configured bounded attempts.
- **Invalid structured output**: inspect model/version and prompt changes; the strict application
  schema intentionally rejects unknown channel/objective values and out-of-range scores.
- **Readiness returns 503**: verify Postgres DNS, credentials, migration status, and connection
  capacity.
- **Rows are skipped**: the exact canonical JSON input already exists. The result includes the
  existing campaign ID.

## Deployment notes

Run migrations as part of a controlled release step (the included Docker command does this for a
single-instance demo). For multi-replica production deployments, run migrations once in a release
job, configure TLS at ingress, scope database credentials, use secret management and backups, and
configure request/body limits and rate limits at the gateway. Alert on repeated ingestion failures,
database readiness failures, and unusual model latency/cost.
