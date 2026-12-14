import hmac
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Campaign
from app.schemas import (
    CampaignChannel,
    CampaignListResponse,
    CampaignRead,
    IngestRequest,
    IngestResponse,
)
from app.services.grok import GrokEnricher
from app.services.ingestion import ingest_campaigns

router = APIRouter(prefix="/campaigns", tags=["campaigns"])
DbSession = Annotated[Session, Depends(get_db)]


def require_api_key(
    supplied_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> None:
    expected_key = get_settings().api_key
    if expected_key and (
        supplied_key is None or not hmac.compare_digest(supplied_key, expected_key)
    ):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


@router.post("/ingest", response_model=IngestResponse, status_code=200)
def ingest(
    request: IngestRequest,
    db: DbSession,
    _: Annotated[None, Depends(require_api_key)],
) -> IngestResponse:
    return ingest_campaigns(db, request.campaigns, GrokEnricher(get_settings()))


@router.get("", response_model=CampaignListResponse)
def list_campaigns(
    db: DbSession,
    channel: CampaignChannel | None = None,
    min_health_score: Annotated[int | None, Query(ge=0, le=100)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    _: Annotated[None, Depends(require_api_key)] = None,
) -> CampaignListResponse:
    filters = []
    if channel is not None:
        filters.append(Campaign.normalized_channel == channel)
    if min_health_score is not None:
        filters.append(Campaign.health_score >= min_health_score)

    total = db.scalar(select(func.count()).select_from(Campaign).where(*filters)) or 0
    items = db.scalars(
        select(Campaign)
        .where(*filters)
        .order_by(Campaign.created_at.desc(), Campaign.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return CampaignListResponse(items=items, total=total, limit=limit, offset=offset)


@router.get("/{campaign_id}", response_model=CampaignRead)
def get_campaign(
    campaign_id: UUID,
    db: DbSession,
    _: Annotated[None, Depends(require_api_key)],
) -> CampaignRead:
    campaign = db.get(Campaign, campaign_id)
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign
