import hashlib
import json
import logging
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Campaign, IngestionBatch, IngestionFailure
from app.schemas import IngestResponse, IngestRowResult
from app.services.grok import EnrichmentError, GrokEnricher

logger = logging.getLogger(__name__)
MAX_ROW_BYTES = 64 * 1024


def _canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _source_key(value: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _record_failure(
    db: Session,
    batch_id: UUID,
    row_index: int,
    error: str,
    raw_data: Any,
    source_key: str | None = None,
) -> None:
    safe_raw = raw_data
    try:
        encoded = _canonical_json(raw_data)
        if len(encoded.encode("utf-8")) > MAX_ROW_BYTES:
            safe_raw = {"_omitted": "row exceeds 64 KiB"}
    except (TypeError, ValueError):
        safe_raw = {"_omitted": "row is not valid JSON"}
    db.add(
        IngestionFailure(
            batch_id=batch_id,
            row_index=row_index,
            source_key=source_key,
            error=error[:1000],
            raw_data=safe_raw,
        )
    )
    db.commit()


def ingest_campaigns(
    db: Session, rows: list[Any], enricher: GrokEnricher
) -> IngestResponse:
    batch = IngestionBatch(id=uuid4(), received_count=len(rows))
    db.add(batch)
    db.commit()

    results: list[IngestRowResult] = []
    succeeded = failed = skipped = 0

    for row_index, raw_data in enumerate(rows):
        if not isinstance(raw_data, dict):
            error = "Campaign row must be a JSON object"
            _record_failure(db, batch.id, row_index, error, raw_data)
            results.append(IngestRowResult(row_index=row_index, status="failed", error=error))
            failed += 1
            continue

        try:
            encoded = _canonical_json(raw_data)
        except (TypeError, ValueError):
            error = "Campaign row must contain valid JSON values"
            _record_failure(db, batch.id, row_index, error, raw_data)
            results.append(IngestRowResult(row_index=row_index, status="failed", error=error))
            failed += 1
            continue

        if len(encoded.encode("utf-8")) > MAX_ROW_BYTES:
            error = "Campaign row exceeds the 64 KiB limit"
            _record_failure(db, batch.id, row_index, error, raw_data)
            results.append(IngestRowResult(row_index=row_index, status="failed", error=error))
            failed += 1
            continue

        source_key = _source_key(raw_data)
        existing = db.scalar(select(Campaign).where(Campaign.source_key == source_key))
        if existing:
            results.append(
                IngestRowResult(
                    row_index=row_index, status="skipped", campaign_id=existing.id
                )
            )
            skipped += 1
            continue

        try:
            enrichment = enricher.enrich(raw_data)
        except EnrichmentError as exc:
            logger.info("Campaign row %s enrichment failed: %s", row_index, exc)
            _record_failure(db, batch.id, row_index, str(exc), raw_data, source_key)
            results.append(
                IngestRowResult(row_index=row_index, status="failed", error=str(exc))
            )
            failed += 1
            continue

        campaign = Campaign(
            source_key=source_key,
            raw_data=raw_data,
            normalized_channel=enrichment.normalized_channel,
            objective=enrichment.objective,
            description=enrichment.description,
            health_score=enrichment.health_score,
            health_rationale=enrichment.health_rationale,
        )
        db.add(campaign)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            existing = db.scalar(select(Campaign).where(Campaign.source_key == source_key))
            if existing is None:
                raise
            results.append(
                IngestRowResult(
                    row_index=row_index, status="skipped", campaign_id=existing.id
                )
            )
            skipped += 1
            continue

        results.append(
            IngestRowResult(row_index=row_index, status="succeeded", campaign_id=campaign.id)
        )
        succeeded += 1

    batch.succeeded_count = succeeded
    batch.failed_count = failed
    batch.skipped_count = skipped
    db.commit()
    return IngestResponse(
        batch_id=batch.id,
        received_count=len(rows),
        succeeded_count=succeeded,
        failed_count=failed,
        skipped_count=skipped,
        results=results,
    )
