import logging

from fastapi import FastAPI

from app.api.campaigns import router as campaigns_router
from app.api.health import router as health_router
from app.config import get_settings

settings = get_settings()
logging.basicConfig(level=settings.log_level.upper())

app = FastAPI(
    title="Campaign Intelligence API",
    description="Ingest, enrich, store, and retrieve marketing campaign records.",
    version="0.1.0",
)
app.include_router(health_router)
app.include_router(campaigns_router)
