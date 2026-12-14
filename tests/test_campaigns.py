from app.api import campaigns as campaigns_api
from app.config import get_settings
from app.schemas import CampaignChannel, CampaignEnrichment, CampaignObjective
from app.services.grok import EnrichmentError


class FakeGrokEnricher:
    def __init__(self, _settings):
        pass

    def enrich(self, campaign):
        if campaign.get("name") == "model-error":
            raise EnrichmentError("Grok returned invalid structured output")
        return CampaignEnrichment(
            normalized_channel=CampaignChannel.EMAIL,
            objective=CampaignObjective.RETENTION,
            description="Customer retention email campaign",
            health_score=82,
            health_rationale="Key delivery and outcome fields are present.",
        )


def test_ingest_isolates_row_failures_and_is_idempotent(client, monkeypatch):
    monkeypatch.setattr(campaigns_api, "GrokEnricher", FakeGrokEnricher)
    payload = {
        "campaigns": [
            {"name": "spring-retention", "channel": "e-mail"},
            "not-an-object",
            {"name": "model-error", "channel": "email"},
        ]
    }

    response = client.post("/campaigns/ingest", json=payload)

    assert response.status_code == 200
    report = response.json()
    assert (
        report["received_count"],
        report["succeeded_count"],
        report["failed_count"],
        report["skipped_count"],
    ) == (3, 1, 2, 0)
    assert [row["status"] for row in report["results"]] == [
        "succeeded",
        "failed",
        "failed",
    ]

    repeated = client.post(
        "/campaigns/ingest",
        json={"campaigns": [{"name": "spring-retention", "channel": "e-mail"}]},
    )
    assert repeated.status_code == 200
    assert repeated.json()["skipped_count"] == 1
    assert repeated.json()["succeeded_count"] == 0

    listing = client.get("/campaigns?channel=email&min_health_score=80")
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    campaign_id = listing.json()["items"][0]["id"]

    detail = client.get(f"/campaigns/{campaign_id}")
    assert detail.status_code == 200
    assert detail.json()["objective"] == "retention"

    assert client.get("/campaigns?min_health_score=101").status_code == 422
    assert client.get("/campaigns/00000000-0000-0000-0000-000000000000").status_code == 404


def test_campaign_endpoints_require_configured_api_key(client, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "api_key", "test-secret")

    assert client.get("/campaigns").status_code == 401
    assert client.get("/campaigns", headers={"X-API-Key": "wrong"}).status_code == 401
    assert (
        client.get("/campaigns", headers={"X-API-Key": "test-secret"}).status_code == 200
    )
    assert client.get("/health/live").status_code == 200


def test_enrichment_contract_rejects_out_of_range_health_score():
    try:
        CampaignEnrichment(
            normalized_channel="email",
            objective="retention",
            description="Description",
            health_score=101,
            health_rationale="Reason",
        )
    except ValueError:
        pass
    else:
        raise AssertionError("health score above 100 should be rejected")
