# Test the API with Postman

The Postman files in [`postman/`](../postman/) let a new developer import the requests and test the
local API without manually entering every URL.

## Import the collection and environment

1. Start the project with `docker compose up --build -d` from the repository root.
2. In Postman, choose **Import** and import both:
   - `postman/Campaign-Intelligence-Local.postman_collection.json`
   - `postman/Campaign-Intelligence-Local.postman_environment.json`
3. Select the **Campaign Intelligence - Local** environment at the top-right.
4. Confirm `baseUrl` is `http://localhost:8000`.
5. In development, leave `apiKey` empty. If you set `API_KEY` in `.env`, enter the same value in
   the environment's `apiKey` variable. Do not export or share an environment containing secrets.
6. If using Postman in a browser, select the Postman Desktop Agent so it can reach local `localhost`.

## Run requests in order

| Order | Request | What to check |
| --- | --- | --- |
| 1 | **Health - liveness** | HTTP 200 and `{"status":"live"}` means the API process is running. |
| 2 | **Health - database readiness** | HTTP 200 and `"database":"connected"` means PostgreSQL is reachable. |
| 3 | **Campaigns - ingest sample rows** | Each input row has `succeeded`, `failed`, or `skipped` status. A successful campaign ID is saved as `campaignId` in the selected Postman environment. This request calls Grok and can incur provider usage. |
| 4 | **Campaigns - list all** | Returns stored enriched records and a total count. |
| 5 | **Campaigns - filter by channel and score** | Demonstrates channel and minimum-score filtering. An empty `items` array is valid if no records match. |
| 6 | **Campaigns - get one by ID** | Uses the saved `campaignId`; run ingest first. |
| 7 | **OpenAPI schema** | Returns the API contract as JSON. |

The ingest collection request uses a fixed sample payload. Running it again submits identical rows;
the expected idempotent result is `skipped`, not a duplicate campaign. If an initial row fails, fix
the cause and rerun ingest; successful campaign IDs are captured automatically.

## Complete URL list

With the included environment selected, requests use `{{baseUrl}}`. These are the corresponding
local URLs:

| Method | URL | Purpose |
| --- | --- | --- |
| `GET` | `http://localhost:8000/health/live` | API process health |
| `GET` | `http://localhost:8000/health/ready` | PostgreSQL connectivity |
| `POST` | `http://localhost:8000/campaigns/ingest` | Ingest and enrich campaign rows |
| `GET` | `http://localhost:8000/campaigns?limit=20&offset=0` | List stored campaigns |
| `GET` | `http://localhost:8000/campaigns?channel=paid_social&min_health_score=50&limit=20&offset=0` | Filter campaigns |
| `GET` | `http://localhost:8000/campaigns/{{campaignId}}` | Retrieve one campaign |
| `GET` | `http://localhost:8000/openapi.json` | OpenAPI schema |

For campaign filters, `channel` must be one of `paid_social`, `search`, `display`, `email`, `sms`,
`video`, `affiliate`, or `other`. `min_health_score` must be between 0 and 100. The list endpoint
also accepts `limit` (1–100) and `offset` (0 or greater).

## How to read the ingest answer

- `received_count`: number of rows submitted.
- `succeeded_count`: rows enriched and stored.
- `failed_count`: rows that could not be processed; see their `error` and `row_index`.
- `skipped_count`: exact duplicate source rows already stored.
- `results`: one status per input row, with the stored `campaign_id` for success or duplicate rows.

Open the **Get one by ID** response to explain the final fields: `normalized_channel`, `objective`,
`description`, `health_score`, `health_rationale`, and the original `raw_data`.

## Troubleshooting

- **Could not connect:** run `docker compose ps`; if stopped, use `docker compose up --build -d`.
- **Readiness is not 200:** inspect `docker compose logs db` and `docker compose logs api`.
- **401 Unauthorized:** set the Postman `apiKey` environment value to match `API_KEY` in `.env`.
- **Grok request failed:** check that `XAI_API_KEY` and `XAI_MODEL` are configured and enabled for
  your xAI account. Inspect the row-level error and API logs.
- **Detail request returns 422 or 404:** run ingest first and ensure Postman selected the correct
  environment; `campaignId` is populated from a successful/duplicate ingest result.

Do not share screenshots or exported Postman environments containing API keys or campaign data.
