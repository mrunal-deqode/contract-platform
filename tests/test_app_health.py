"""Tests for the FastAPI skeleton and settings (Stage 2, issue #28)."""

from fastapi.testclient import TestClient

from app.main import app
from app.settings import get_settings

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_settings_loaded():
    settings = get_settings()
    assert settings.app_name
    assert settings.database_url.startswith("sqlite")
