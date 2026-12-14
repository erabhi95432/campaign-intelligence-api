# Architecture and data flow

## What this service does

This is the backend-only vertical slice from the practical exercise: messy marketing campaign
records enter through FastAPI, Grok normalizes each record into a validated structure, PostgreSQL
stores both the source and enrichment, and clients retrieve enriched campaigns over REST.

```text
Client
  │ X-API-Key (when configured)
  ▼
FastAPI ── validate request / enforce row limits
  │
  ├── row-by-row service ── SHA-256 source key (idempotency)
  │       ├── xAI Grok chat completions (JSON response mode)
  │       ├── Pydantic output validation
  │       └── PostgreSQL commit per campaign
  │
  └── GET filters / campaign detail
          ▼
      PostgreSQL
```

## Project map

| Path | Responsibility |
| --- | --- |
| `app/api/` | HTTP endpoints, query validation, optional API-key guard |
| `app/services/grok.py` | xAI-compatible client, prompt, bounded retries, strict output parsing |
| `app/services/ingestion.py` | Idempotency, row isolation, partial-success reports |
| `app/schemas.py` | Request, response, channel/objective enums, enrichment contract |
| `app/models.py` | SQLAlchemy persistence models |
| `migrations/` | Versioned Alembic database schema |
| `tests/` | Offline API and business-logic verification; no real API key required |
| `docs/` | API contract, operations, and a team walkthrough |

## Data model

- `campaigns`: original JSON, normalized channel, inferred objective, concise description,
  0–100 data-health score and rationale. `source_key` is a unique SHA-256 hash of canonical JSON;
  submitting identical source data again is skipped.
- `ingestion_batches`: per-request totals for accepted, failed, and duplicate rows.
- `ingestion_failures`: row index, safe failure reason, and source data (capped to avoid storing
  oversized invalid rows). The API response also reports the row-specific outcome.

The migration uses PostgreSQL JSONB for raw data and indexes channel, score, source key, and batch
failure lookups. SQLAlchemy's generic JSON type keeps local SQLite-backed tests practical.

## Enrichment contract and prompt choices

Every model result must validate against `CampaignEnrichment`:

- Channel: `paid_social`, `search`, `display`, `email`, `sms`, `video`, `affiliate`, or `other`.
- Objective: `awareness`, `consideration`, `conversion`, or `retention`.
- Description and rationale: non-empty, bounded strings.
- Health: integer from 0 to 100. It measures data/measurement quality, not campaign performance.

The prompt asks for factual classification, gives the channel taxonomy, treats source values as
untrusted data, and explicitly avoids scoring high spend as healthy data. Grok is configured for
JSON response mode; Pydantic performs the authoritative validation. Invalid output is retried and
then reported as a row failure; the service never silently invents a fallback enrichment.

## Reliability decisions

- Each campaign is committed separately so one malformed record or model failure does not roll back
  neighboring successes.
- Grok attempts are bounded (default two) and SDK auto-retries are disabled to keep retry behavior
  predictable.
- An identical record is skipped before making another model call. A unique database constraint
  also handles concurrent duplicate submissions.
- Requests contain 1–500 rows; each row is limited to 64 KiB.
- `/health/live` checks process liveness. `/health/ready` verifies the database connection.
- No tools are exposed to the model. This is a bounded enrichment call, not an autonomous agent.

## Production boundary

This repository is a production-oriented backend foundation, not a claim that every deployment
requirement is already solved. Before exposing it publicly, deploy behind TLS and a managed secrets
store; configure `APP_ENV=production`, `API_KEY`, and `XAI_API_KEY`; set database backups/retention;
and add your organization's rate limits, central log/trace/metric exporter, and alerting. Keep
campaign input free of personal or sensitive data unless your data policy explicitly permits it.
