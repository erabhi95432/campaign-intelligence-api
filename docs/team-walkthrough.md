# Team walkthrough: explain the vertical slice

## One-minute summary

“We accept inconsistent campaign exports through one API. The service sends each row to Grok with a
small, explicit classification contract, validates the answer in Python, and commits each enriched
row independently to PostgreSQL. That gives us traceable source data, predictable output fields,
safe partial success, and filterable reads. Duplicate exports are idempotent.”

## Walk through the request

1. A client submits a JSON array to `POST /campaigns/ingest`.
2. FastAPI validates the envelope. The service rejects a non-object or oversized row individually.
3. A stable hash checks whether the exact source row has already been processed.
4. Grok maps channel text to the supported taxonomy, infers the objective, describes the record,
   and rates data health with a reason.
5. Pydantic rejects missing fields, unknown enum values, extra fields, and scores outside 0–100.
6. A valid row is stored with its original payload. A failed row is stored in the failure table;
   the batch continues.
7. Clients retrieve records by channel/score or by ID.

## Choices worth defending

- **Why JSON response mode plus Pydantic?** It keeps the integration simple while giving the
  application its own strict contract. A provider response is never trusted just because it is JSON.
- **Why score data health, not performance?** Sparse/malformed exports should be flagged without
  pretending that spend or conversion volume is a measure of data quality.
- **Why commit per row?** A bad model response or one junk source row should not discard useful rows.
- **Why a deterministic hash?** It makes exact re-ingestion safe without requiring a source-system
  campaign ID that may be missing or inconsistent.
- **Why skip, not overwrite?** Reprocessing changed model behavior should be an explicit future
  versioning decision, not an accidental mutation of the first result.
- **Why no agent framework/tools?** This exercise is a bounded, single-step classification task.
  Adding autonomous tools or a multi-agent framework would increase failure modes without adding
  value. The Grok adapter can later sit behind a workflow/orchestration layer if requirements grow.

## Trade-offs and next increments

- This MVP uses one Grok request per row. Large imports should move to a durable queue with
  back-pressure, retries, and a batch-status endpoint.
- Exact source duplicates are idempotent; semantically equivalent but differently formatted rows
  are not. A stable upstream campaign ID could be added as a second identity strategy.
- Health scoring is model judgment, not a calibrated metric. Add labeled examples, human review,
  disagreement tracking, and offline evaluations before using scores for automated decisions.
- Add OpenTelemetry/metrics, centralized error reporting, audit/retention policy, and a managed
  secret provider in the target environment.

## Demo checklist

1. Start the API and Postgres as shown in the root README.
2. Submit the sample JSON to `/campaigns/ingest`.
3. Point out per-row totals and the row index if one model result fails.
4. Query `/campaigns?channel=paid_social&min_health_score=50`.
5. Fetch one `campaign_id` from the ingest result.
6. Submit the identical input again and show `skipped_count` increasing without a second model call.
