"""FastAPI application entry point (handbook Stage 2)."""

from __future__ import annotations

from fastapi import Depends, FastAPI

from app.auth import get_current_user, router as auth_router
from app.contracts import router as contracts_router
from app.models import User
from app.reviews import router as reviews_router
from app.search import router as search_router
from app.settings import get_settings

settings = get_settings()

app = FastAPI(title=settings.app_name, version="0.1.0")

app.include_router(auth_router)
app.include_router(contracts_router)
app.include_router(search_router)
app.include_router(reviews_router)


@app.get("/health")
def health() -> dict[str, str]:
    """Health check used by tests, monitoring and Docker Compose."""
    return {"status": "ok"}


@app.get("/auth/me")
def me(user: User = Depends(get_current_user)) -> dict[str, str]:
    """Protected route: returns the logged-in user."""
    return {"email": user.email, "role": user.role}
