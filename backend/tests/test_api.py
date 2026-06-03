"""Smoke tests for the FastAPI app."""
from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)


def test_root():
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["name"] == "CloudCost AI"


def test_health():
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
