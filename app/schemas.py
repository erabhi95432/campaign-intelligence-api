from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CampaignChannel(StrEnum):
    PAID_SOCIAL = "paid_social"
    SEARCH = "search"
    DISPLAY = "display"
    EMAIL = "email"
    SMS = "sms"
    VIDEO = "video"
    AFFILIATE = "affiliate"
    OTHER = "other"


class CampaignObjective(StrEnum):
    AWARENESS = "awareness"
    CONSIDERATION = "consideration"
    CONVERSION = "conversion"
    RETENTION = "retention"


class CampaignEnrichment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    normalized_channel: CampaignChannel
    objective: CampaignObjective
    description: str = Field(min_length=1, max_length=500)
    health_score: int = Field(ge=0, le=100)
    health_rationale: str = Field(min_length=1, max_length=500)


class IngestRequest(BaseModel):
    campaigns: list[Any] = Field(min_length=1, max_length=500)


class IngestRowResult(BaseModel):
    row_index: int
    status: str
    campaign_id: UUID | None = None
    error: str | None = None


class IngestResponse(BaseModel):
    batch_id: UUID
    received_count: int
    succeeded_count: int
    failed_count: int
    skipped_count: int
    results: list[IngestRowResult]


class CampaignRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    normalized_channel: CampaignChannel
    objective: CampaignObjective
    description: str
    health_score: int
    health_rationale: str
    raw_data: dict[str, Any]
    created_at: datetime


class CampaignListResponse(BaseModel):
    items: list[CampaignRead]
    total: int
    limit: int
    offset: int
