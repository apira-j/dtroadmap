"""API tests without LLM calls (health, validation, error codes). Run: pytest -q"""
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_pipeline_info():
    assert "routing" in client.get("/pipeline-info").json()


def test_too_short_case_rejected():
    assert client.post("/analyze", json={"business_text": "too short"}).status_code == 422


def test_bad_mode_rejected():
    assert client.post("/run", json={"business_text": "x" * 300, "mode": "turbo"}).status_code == 422


def test_generate_roadmap_requires_analysis_fields():
    assert client.post("/generate-roadmap", json={"analysis": {"planner": {}}}).status_code == 422
