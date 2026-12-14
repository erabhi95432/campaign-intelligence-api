# Project structure guide

This guide explains the repository layout and how a campaign record moves through the backend.
It is written as a walkthrough for explaining the project to teammates.

## Repository tree

```text
croftInterview/
├── .dockerignore
├── .env.example
├── .gitignore
├── Dockerfile
├── Makefile
├── README.md
├── alembic.ini
├── docker-compose.yml
├── pyproject.toml
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── database.py
│   ├── main.py
│   ├── models.py
│   ├── schemas.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── campaigns.py
│   │   └── health.py
│   └── services/
│       ├── __init__.py
│       ├── grok.py
│       └── ingestion.py
├── docs/
│   ├── api.md
│   ├── architecture.md
│   ├── operations.md
│   ├── project-structure.md
│   └── team-walkthrough.md
├── examples/
│   └── campaigns_raw.json
├── migrations/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 0001_campaign_storage.py
├── postman/
│   ├── Campaign-Intelligence-Local.postman_collection.json
│   └── Campaign-Intelligence-Local.postman_environment.json
└── tests/
    ├── conftest.py
    └── test_campaigns.py
```

`.env` is intentionally not shown in the tracked tree. It is a local-only file for secrets and
configuration; `.gitignore` excludes it and `.dockerignore` keeps it out of the Docker build context.
The checked-in `.env.example` contains placeholders only.

## Root files

| File | Purpose |
| --- | --- |
| `README.md` | Quick start, demo commands, configuration, and links to the detailed guides. |
| `pyproject.toml` | Python package metadata, runtime/dev dependencies, pytest and Ruff settings. |
| `Dockerfile` | Builds the API container from the Python package. |
| `docker-compose.yml` | Starts PostgreSQL and the API for a local demo. |
| `Makefile` | Short commands for install, tests, lint, local run, and database migration. |
| `.env.example` | Names and safe defaults for required environment settings. Copy to `.env` locally. |
| `.gitignore` | Keeps secrets, Python caches, test output, and generated package metadata out of Git. |
| `.dockerignore` | Prevents secrets, local environments, caches, and tests from entering the image build context. |
| `alembic.ini` | Alembic migration runner configuration; the database URL is overridden from settings. |

## Application code

### `app/main.py`

Creates the FastAPI application, adds route groups, and configures application logging. Swagger UI
and OpenAPI are generated automatically by FastAPI.

### `app/config.py`

Reads environment variables such as `DATABASE_URL`, `XAI_API_KEY`, `XAI_MODEL`, and `API_KEY`.
Production mode refuses to start without the API and Grok secrets.

### `app/database.py`

Creates the SQLAlchemy engine and session factory, and supplies a request-scoped database session.

### `app/models.py`

Defines the PostgreSQL persistence tables:

- `Campaign`: original input plus normalized channel, objective, description, score, and rationale.
- `IngestionBatch`: summary counts for one ingest request.
- `IngestionFailure`: input row index and a safe failure reason when a row cannot be enriched.

### `app/schemas.py`

Defines the API request/response data contracts, allowed channel/objective values, and strict
Pydantic validation for Grok output.

### `app/api/`

- `campaigns.py`: ingestion, filtered list, and single-campaign retrieval routes; optional
  `X-API-Key` authentication.
- `health.py`: unauthenticated liveness and PostgreSQL readiness routes for local/orchestrator checks.

### `app/services/`

- `grok.py`: xAI-compatible OpenAI client setup, classification prompt, bounded retries, and
  structured response validation.
- `ingestion.py`: row-by-row processing, input size checks, deterministic source hashing, duplicate
  skipping, per-row failure persistence, and batch result counts.

## Database migrations

`migrations/env.py` loads the configured database URL and SQLAlchemy metadata.
`migrations/versions/0001_campaign_storage.py` creates the campaign, batch, and failure tables plus
PostgreSQL enum types and indexes. Apply it with `make migrate` or `alembic upgrade head`.

Migrations are versioned separately from SQLAlchemy model declarations so deployment schema changes
are reviewable and repeatable.

## Tests and example data

- `tests/conftest.py` creates an isolated in-memory SQLite database and FastAPI test client.
- `tests/test_campaigns.py` uses a fake Grok adapter to cover partial failures, idempotency, retrieval,
  filters, authentication, and output validation without sending data to an LLM.
- `examples/campaigns_raw.json` is intentionally messy demo input modeled on the brief; it is not the
  original campaign export.

## Documentation

- `docs/architecture.md`: data flow, schema, prompt and reliability decisions.
- `docs/api.md`: endpoint contracts, filters, and error behavior.
- `docs/operations.md`: settings, commands, troubleshooting, and deployment notes.
- `docs/team-walkthrough.md`: a short explanation and design choices for a live team discussion.
- `docs/project-structure.md`: this file.
- `docs/postman.md`: importing and running the Postman API collection.

## Postman assets

- `postman/Campaign-Intelligence-Local.postman_collection.json`: ready-to-import endpoint requests
  with response checks and automatic capture of a successful campaign ID.
- `postman/Campaign-Intelligence-Local.postman_environment.json`: local base URL, optional API key,
  and campaign ID variables. The API key value is intentionally empty.

## Explain one request end to end

1. `POST /campaigns/ingest` is declared in `app/api/campaigns.py`.
2. FastAPI validates the request envelope using `IngestRequest` in `app/schemas.py`.
3. `app/services/ingestion.py` validates each row, computes its stable hash, and skips exact repeats.
4. `app/services/grok.py` sends the row to Grok and validates the returned structure.
5. SQLAlchemy models in `app/models.py` persist each row independently in PostgreSQL.
6. The response includes batch totals and a status for every submitted row.
7. `GET /campaigns` and `GET /campaigns/{id}` return the stored normalized result.

## About `PKG-INFO`

`campaign_intelligence_api.egg-info/PKG-INFO` is generated by `pip install -e .`. It contains
package metadata and a copy of the README for package distribution; it is not an application module
or the original campaign input. It is ignored by Git and can be regenerated by reinstalling the
package.
