"""Tests for login, JWT auth, and permission checks (Stage 2, issue #30)."""

from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.auth import check_permission, require_roles
from app.db import get_db
from app.main import app
from app.models import User
from app.security import create_access_token, hash_password
from app.settings import get_settings

REPO_ROOT = Path(__file__).parent.parent
ALEMBIC_INI = REPO_ROOT / "alembic.ini"


# Test-only route guarded by require_roles("admin") — used by test_require_roles_dependency.
# Defined at module level so it is registered once on the app.
from fastapi import Depends as _Depends  # noqa: E402

from app.auth import require_roles as _require_roles  # noqa: E402


@app.get("/test-admin-only")
def _test_admin_only(user: User = _Depends(_require_roles("admin"))) -> dict[str, bool]:
    return {"ok": True}


@pytest.fixture
def client_with_db(tmp_path, monkeypatch) -> Generator[TestClient, None, None]:
    db_path = tmp_path / "auth_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    get_settings.cache_clear()

    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("script_location", str(REPO_ROOT / "migrations"))
    command.upgrade(cfg, "head")

    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    TestSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    with TestSession() as session:
        session.add(
            User(
                email="alice@example.com",
                hashed_password=hash_password("secret123"),
                role="analyst",
            )
        )
        session.add(
            User(
                email="admin@example.com",
                hashed_password=hash_password("adminpass"),
                role="admin",
            )
        )
        session.commit()

    def override_get_db() -> Generator[Session, None, None]:
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
        get_settings.cache_clear()


def test_login_success_returns_token(client_with_db):
    r = client_with_db.post(
        "/auth/login", json={"email": "alice@example.com", "password": "secret123"}
    )
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer"
    assert isinstance(body["access_token"], str) and body["access_token"]


def test_login_wrong_password_401(client_with_db):
    r = client_with_db.post(
        "/auth/login", json={"email": "alice@example.com", "password": "wrong"}
    )
    assert r.status_code == 401


def test_login_unknown_email_401(client_with_db):
    r = client_with_db.post(
        "/auth/login", json={"email": "nobody@example.com", "password": "x"}
    )
    assert r.status_code == 401


def test_protected_route_without_token_401(client_with_db):
    r = client_with_db.get("/auth/me")
    assert r.status_code == 401


def test_protected_route_with_token_200(client_with_db):
    login = client_with_db.post(
        "/auth/login", json={"email": "alice@example.com", "password": "secret123"}
    )
    token = login.json()["access_token"]
    r = client_with_db.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json() == {"email": "alice@example.com", "role": "analyst"}


def test_tampered_token_401(client_with_db):
    login = client_with_db.post(
        "/auth/login", json={"email": "alice@example.com", "password": "secret123"}
    )
    token = login.json()["access_token"] + "x"
    r = client_with_db.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_expired_token_401(client_with_db):
    expired = create_access_token("alice@example.com", expires_minutes=-1)
    r = client_with_db.get("/auth/me", headers={"Authorization": f"Bearer {expired}"})
    assert r.status_code == 401


def test_check_permission_roles():
    admin = User(email="a@x", hashed_password="h", role="admin")
    analyst = User(email="b@x", hashed_password="h", role="analyst")
    reviewer = User(email="c@x", hashed_password="h", role="reviewer")
    unknown = User(email="d@x", hashed_password="h", role="guest")
    assert check_permission(admin) is True
    assert check_permission(analyst) is True
    assert check_permission(reviewer) is True
    assert check_permission(unknown) is False


def test_require_roles_dependency(client_with_db):
    analyst_token = create_access_token("alice@example.com")
    admin_token = create_access_token("admin@example.com")

    r1 = client_with_db.get(
        "/test-admin-only", headers={"Authorization": f"Bearer {analyst_token}"}
    )
    assert r1.status_code == 403

    r2 = client_with_db.get(
        "/test-admin-only", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert r2.status_code == 200
    assert r2.json() == {"ok": True}
