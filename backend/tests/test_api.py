"""Smoke tests for the FastAPI app."""
import pandas as pd
from app.api import routes
from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)


def _analytics_df() -> pd.DataFrame:
    rows = []
    for service, cost, usage, capacity in [
        ("AmazonEC2", 1000.0, 9000.0, 12000.0),
        ("AmazonS3", 350.0, 30000.0, 52000.0),
    ]:
        rows.append(
            {
                "usage_date": pd.Timestamp("2026-05-01"),
                "account_id": "111122223333",
                "service": service,
                "usage_type": "sample",
                "usage_amount": usage,
                "cost": cost,
                "rate": cost / usage,
                "region": "us-east-1",
                "environment": "production",
                "team": "platform",
                "on_demand_cost": cost * 1.15,
                "reserved_effective_cost": cost * 0.72,
                "savings_plan_effective_cost": cost * 0.80,
                "reserved_coverage_pct": 0.25,
                "savings_plan_coverage_pct": 0.20,
                "spot_mix_pct": 0.04,
                "provisioned_units": capacity,
                "utilized_units": usage,
                "utilization_pct": usage / capacity,
                "estimated_revenue": cost * 2.0,
                "gross_margin": cost,
                "budget_amount": cost * 1.2,
            }
        )
    return pd.DataFrame(rows)


def _patch_analytics_data(monkeypatch):
    monkeypatch.setattr(routes, "_data", _analytics_df)


def test_root():
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["name"] == "CloudCost AI"


def test_health():
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_unit_economics_endpoint(monkeypatch):
    _patch_analytics_data(monkeypatch)
    r = client.get("/api/v1/analytics/unit-economics")
    assert r.status_code == 200
    body = r.json()
    assert body["total_cost"] > 0
    assert body["avg_cost_per_unit"] > 0
    assert len(body["by_service"]) >= 1


def test_pricing_optimization_endpoint(monkeypatch):
    _patch_analytics_data(monkeypatch)
    r = client.get("/api/v1/analytics/pricing-optimization")
    assert r.status_code == 200
    body = r.json()
    assert body["total_current_cost"] > 0
    assert "opportunities" in body
    assert body["opportunities"][0]["recommendation"]


def test_capacity_plan_endpoint(monkeypatch):
    _patch_analytics_data(monkeypatch)
    r = client.get("/api/v1/analytics/capacity-plan")
    assert r.status_code == 200
    body = r.json()
    assert len(body["plans"]) >= 1
    assert body["plans"][0]["risk"] in {"low", "medium", "high"}


def test_revenue_optimization_endpoint(monkeypatch):
    _patch_analytics_data(monkeypatch)
    r = client.get("/api/v1/analytics/revenue-optimization")
    assert r.status_code == 200
    body = r.json()
    assert body["total_revenue"] > body["total_cost"]
    assert body["gross_margin_pct"] > 0


def test_what_if_endpoint(monkeypatch):
    _patch_analytics_data(monkeypatch)
    r = client.get(
        "/api/v1/analytics/what-if",
        params={
            "service": "AmazonEC2",
            "usage_growth_pct": 0.2,
            "commitment_coverage_pct": 0.6,
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["service"] == "AmazonEC2"
    assert body["projected_usage"] > body["current_usage"]
