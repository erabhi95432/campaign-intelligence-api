# API reference

Interactive OpenAPI documentation is available at `/docs`; the generated OpenAPI schema is at
`/openapi.json`.

If `API_KEY` is configured, send it in `X-API-Key` for every `/campaigns` route. Health routes remain
unauthenticated for container orchestration. Production settings require an API key and Grok key.

## `POST /campaigns/ingest`

Ingest one to 500 campaign rows. Each row is processed independently.

```json
{
  "campaigns": [
    {
      "campaign_name": "Spring loyalty",
      "channel": "E-Mail",
      "objective": "repeat purchase",
      "spend": "$1,250",
      "conversions": "41",
      "notes": "Fields came from a spreadsheet export"
    },
    {
      "name": "Search launch",
      "source": "google ads",
      "clicks": "not available"
    }
  ]
}
```

Success response (HTTP 200), including partial failures:

```json
{
  "batch_id": "UUID",
  "received_count": 2,
  "succeeded_count": 1,
  "failed_count": 1,
  "skipped_count": 0,
  "results": [
    {"row_index": 0, "status": "succeeded", "campaign_id": "UUID", "error": null},
    {"row_index": 1, "status": "failed", "campaign_id": null, "error": "Grok request failed ..."}
  ]
}
```

Rows that are not objects, exceed 64 KiB, or fail Grok/output validation are reported as failed;
other rows still continue. Duplicate canonical source records return `skipped`. A malformed request
envelope (empty list, over 500 rows, or non-list `campaigns`) is rejected with HTTP 422.

## `GET /campaigns`

List records, newest first. Supports `channel` (`paid_social`, `search`, `display`, `email`, `sms`,
`video`, `affiliate`, `other`), `min_health_score` (0–100), `limit` (1–100, default 20), and
`offset` (default 0).

```text
GET /campaigns?channel=email&min_health_score=60&limit=20&offset=0
```

Returns `{ "items": [...], "total": N, "limit": 20, "offset": 0 }`.

## `GET /campaigns/{campaign_id}`

Returns one enriched campaign by UUID or HTTP 404. The raw input is included so operators can
explain how the normalized result relates to the source export.

## Health

- `GET /health/live` — process is running.
- `GET /health/ready` — database query succeeds; returns HTTP 503 when unavailable.

## Error behavior

- HTTP 401: missing/invalid configured API key.
- HTTP 404: campaign UUID does not exist.
- HTTP 422: request or query parameters are invalid.
- HTTP 200 from ingestion with per-row failures: batch was handled and the `results` array says
  what happened to each row.
- HTTP 503 from readiness: database is unavailable.
- Database/infrastructure failures during a write are surfaced as server errors rather than being
  mislabeled as successful partial ingestion.
