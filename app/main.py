"""FastAPI application entry point (handbook Stage 2)."""

from __future__ import annotations

from fastapi import FastAPI

from app.settings import get_settings

settings = get_settings()

app = FastAPI(title=settings.app_name, version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """Health check used by tests, monitoring and Docker Compose."""
    return {"status": "ok"}
