"""Tests for clause keyword search endpoints (Stage 2, issue #32)."""

from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.auth import check_permission as real_check_permission
from app.db import get_db
from app.main import app
from app.models import User
from app.security import hash_password
from app.settings import get_settings
import app.search as search_module

REPO_ROOT = Path(__file__).parent.parent
ALEMBIC_INI = REPO_ROOT / "alembic.ini"
NDA_PATH = REPO_ROOT / "data" / "nda_sample.txt"


@pytest.fixture
def env(tmp_path, monkeypatch):
    db_path = tmp_path / "search_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    get_settings.cache_clear()

    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("script_location", str(REPO_ROOT / "migrations"))
    command.upgrade(cfg, "head")

    engine = create_engine(
        f"sqlite:///{db_path}", connect_args={"check_same_thread": False}
    )
    TestSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    with TestSession() as session:
        session.add(
            User(
                email="alice@example.com",
                hashed_password=hash_password("secret123"),
                role="analyst",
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
        client = TestClient(app)
        yield client, TestSession
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
        get_settings.cache_clear()


def _login(client: TestClient) -> str:
    r = client.post(
        "/auth/login", json={"email": "alice@example.com", "password": "secret123"}
    )
    assert r.status_code == 200
    return r.json()["access_token"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _create_contract(client: TestClient, token: str, title: str) -> int:
    r = client.post("/contracts", json={"title": title}, headers=_auth(token))
    assert r.status_code == 201
    return r.json()["id"]


def _upload(client: TestClient, token: str, contract_id: int, filename: str, data: bytes) -> None:
    r = client.post(
        f"/contracts/{contract_id}/documents",
        files={"file": (filename, data, "text/plain")},
        headers=_auth(token),
    )
    assert r.status_code == 201, r.text


def test_search_in_contract_finds_known_clause(env):
    client, _ = env
    token = _login(client)
    cid = _create_contract(client, token, "NDA Contract")
    _upload(client, token, cid, "nda_sample.txt", NDA_PATH.read_bytes())

    r = client.get(
        f"/contracts/{cid}/clauses/search", params={"q": "Confidential"}, headers=_auth(token)
    )
    assert r.status_code == 200
    results = r.json()
    assert len(results) >= 1
    assert any("Confidential" in row["text"] or "Confidential" in (row["title"] or "") for row in results)
    assert all(row["contract_id"] == cid for row in results)


def test_search_in_contract_no_matches_returns_empty(env):
    client, _ = env
    token = _login(client)
    cid = _create_contract(client, token, "NDA Contract")
    _upload(client, token, cid, "nda_sample.txt", NDA_PATH.read_bytes())

    r = client.get(
        f"/contracts/{cid}/clauses/search", params={"q": "xyzzy"}, headers=_auth(token)
    )
    assert r.status_code == 200
    assert r.json() == []


def test_search_in_contract_unknown_contract_404(env):
    client, _ = env
    token = _login(client)
    r = client.get(
        "/contracts/9999/clauses/search", params={"q": "x"}, headers=_auth(token)
    )
    assert r.status_code == 404


def test_search_in_contract_requires_auth_401(env):
    client, _ = env
    r = client.get("/contracts/1/clauses/search", params={"q": "x"})
    assert r.status_code == 401


def test_search_across_contracts_returns_results_from_multiple(env):
    client, _ = env
    token = _login(client)
    c1 = _create_contract(client, token, "NDA 1")
    c2 = _create_contract(client, token, "NDA 2")
    _upload(client, token, c1, "nda1.txt", NDA_PATH.read_bytes())
    _upload(client, token, c2, "nda2.txt", NDA_PATH.read_bytes())

    r = client.get("/clauses/search", params={"q": "Confidential"}, headers=_auth(token))
    assert r.status_code == 200
    rows = r.json()
    contract_ids = {row["contract_id"] for row in rows}
    assert c1 in contract_ids and c2 in contract_ids


def test_search_across_contracts_requires_auth_401(env):
    client, _ = env
    r = client.get("/clauses/search", params={"q": "x"})
    assert r.status_code == 401


def test_search_empty_query_422(env):
    client, _ = env
    token = _login(client)
    r = client.get("/clauses/search", params={"q": ""}, headers=_auth(token))
    assert r.status_code == 422


def test_search_case_insensitive(env):
    client, _ = env
    token = _login(client)
    cid = _create_contract(client, token, "NDA Contract")
    _upload(client, token, cid, "nda_sample.txt", NDA_PATH.read_bytes())

    r = client.get(
        f"/contracts/{cid}/clauses/search", params={"q": "confidential"}, headers=_auth(token)
    )
    assert r.status_code == 200
    assert len(r.json()) >= 1


def test_search_escapes_percent_wildcard(env):
    client, _ = env
    token = _login(client)
    cid = _create_contract(client, token, "Percent Contract")
    text = "1. Discount\nThe Supplier offers a 50% discount.\n2. Payment\nPay within 30 days.\n"
    _upload(client, token, cid, "percent.txt", text.encode())

    r_percent = client.get(
        f"/contracts/{cid}/clauses/search", params={"q": "50%"}, headers=_auth(token)
    )
    assert r_percent.status_code == 200
    assert len(r_percent.json()) >= 1

    r_bare_percent = client.get(
        f"/contracts/{cid}/clauses/search", params={"q": "%"}, headers=_auth(token)
    )
    assert r_bare_percent.status_code == 200
    rows = r_bare_percent.json()
    assert len(rows) == 1
    assert "50%" in rows[0]["text"]


def test_search_latest_version_first(env):
    client, _ = env
    token = _login(client)
    cid = _create_contract(client, token, "Versioned Contract")
    _upload(client, token, cid, "nda_sample.txt", NDA_PATH.read_bytes())
    other = "MUTUAL NON-DISCLOSURE AGREEMENT\n\n1. Confidential Information means different text.\n"
    _upload(client, token, cid, "nda_v2.txt", other.encode())

    r = client.get(
        f"/contracts/{cid}/clauses/search", params={"q": "Confidential"}, headers=_auth(token)
    )
    rows = r.json()
    assert len(rows) >= 1
    assert rows[0]["version"] == 2


def test_search_checks_permission_per_contract(env, monkeypatch):
    client, _ = env
    token = _login(client)
    c1 = _create_contract(client, token, "Denied Contract")
    c2 = _create_contract(client, token, "Allowed Contract")
    _upload(client, token, c1, "nda1.txt", NDA_PATH.read_bytes())
    _upload(client, token, c2, "nda2.txt", NDA_PATH.read_bytes())

    def fake_check_permission(user, contract=None):
        if contract is not None and contract.id == c1:
            return False
        return real_check_permission(user, contract)

    monkeypatch.setattr(search_module, "check_permission", fake_check_permission)

    r = client.get("/clauses/search", params={"q": "Confidential"}, headers=_auth(token))
    assert r.status_code == 200
    rows = r.json()
    contract_ids = {row["contract_id"] for row in rows}
    assert c1 not in contract_ids
    assert c2 in contract_ids
