"""Tests for compare, review flags, and decisions (Stage 2, issue #33)."""

from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.db import get_db
from app.main import app
from app.models import AuditLog, Decision, ReviewFlag, User
from app.security import hash_password
from app.settings import get_settings

REPO_ROOT = Path(__file__).parent.parent
ALEMBIC_INI = REPO_ROOT / "alembic.ini"


@pytest.fixture
def env(tmp_path, monkeypatch):
    db_path = tmp_path / "reviews_test.db"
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


def _upload(client: TestClient, token: str, contract_id: int, filename: str, data: bytes) -> dict:
    r = client.post(
        f"/contracts/{contract_id}/documents",
        files={"file": (filename, data, "text/plain")},
        headers=_auth(token),
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_compare_detects_changed_clause(env):
    client, _ = env
    token = _login(client)
    cid = _create_contract(client, token, "Versioned Contract")
    v1 = "1. Payment\nThe Buyer shall pay within 30 days.\n2. Law\nGoverned by England.\n"
    v2 = "1. Payment\nThe Buyer shall pay within 60 days.\n2. Law\nGoverned by England.\n"
    _upload(client, token, cid, "v1.txt", v1.encode())
    _upload(client, token, cid, "v2.txt", v2.encode())

    r = client.get(
        f"/contracts/{cid}/compare",
        params={"from_version": 1, "to_version": 2},
        headers=_auth(token),
    )
    assert r.status_code == 200, r.text
    changes = r.json()
    kinds = [c["kind"] for c in changes]
    assert "changed" in kinds
    changed = next(c for c in changes if c["kind"] == "changed")
    assert "30 days" in changed["old_text"]
    assert "60 days" in changed["new_text"]


def test_compare_detects_moved_removed_added(env):
    client, _ = env
    token = _login(client)
    cid = _create_contract(client, token, "Moved Contract")
    v1 = (
        "1. Payment\nThe Buyer shall pay within 30 days.\n"
        "2. Termination\nEither party may end this Agreement with thirty (30) days written notice.\n"
        "3. Governing Law\nGoverned by England and Wales.\n"
    )
    v2 = (
        "1. Payment\nThe Buyer shall pay within 30 days.\n"
        "13. Termination\nEither party may end this Agreement with thirty (30) days written notice.\n"
        "4. Confidentiality\nBoth parties keep information secret.\n"
    )
    _upload(client, token, cid, "v1.txt", v1.encode())
    _upload(client, token, cid, "v2.txt", v2.encode())

    r = client.get(
        f"/contracts/{cid}/compare",
        params={"from_version": 1, "to_version": 2},
        headers=_auth(token),
    )
    assert r.status_code == 200, r.text
    kinds = {c["kind"] for c in r.json()}
    assert "moved" in kinds
    assert "removed" in kinds
    assert "added" in kinds


def test_compare_unknown_version_404(env):
    client, _ = env
    token = _login(client)
    cid = _create_contract(client, token, "No Version")
    _upload(client, token, cid, "v1.txt", b"1. Payment\nPay within 30 days.\n")

    r = client.get(
        f"/contracts/{cid}/compare",
        params={"from_version": 1, "to_version": 99},
        headers=_auth(token),
    )
    assert r.status_code == 404


def test_compare_requires_auth_401(env):
    client, _ = env
    r = client.get("/contracts/1/compare", params={"from_version": 1, "to_version": 2})
    assert r.status_code == 401


def test_compare_unknown_contract_404(env):
    client, _ = env
    token = _login(client)
    r = client.get(
        "/contracts/9999/compare",
        params={"from_version": 1, "to_version": 2},
        headers=_auth(token),
    )
    assert r.status_code == 404


def test_create_flag_returns_201(env):
    client, TestSession = env
    token = _login(client)
    cid = _create_contract(client, token, "Flagged Contract")
    r = client.post(
        f"/contracts/{cid}/flags",
        json={"reason": "liability differs from playbook", "severity": "high"},
        headers=_auth(token),
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "open"
    assert body["reason"] == "liability differs from playbook"
    assert body["severity"] == "high"

    with TestSession() as session:
        flags = list(session.scalars(select(ReviewFlag).where(ReviewFlag.contract_id == cid)))
        assert len(flags) == 1


def test_create_flag_clause_from_other_contract_400(env):
    client, TestSession = env
    token = _login(client)
    c1 = _create_contract(client, token, "Contract A")
    c2 = _create_contract(client, token, "Contract B")
    _upload(client, token, c1, "a.txt", b"1. Payment\nPay within 30 days.\n")

    with TestSession() as session:
        from app.models import Clause
        clause = session.scalar(select(Clause))
        clause_id = clause.id

    r = client.post(
        f"/contracts/{c2}/flags",
        json={"reason": "wrong clause", "clause_id": clause_id},
        headers=_auth(token),
    )
    assert r.status_code == 400


def test_create_flag_requires_auth_401(env):
    client, _ = env
    r = client.post("/contracts/1/flags", json={"reason": "no auth"})
    assert r.status_code == 401


def test_record_decision_sets_decided_by_and_closes_flag(env):
    client, TestSession = env
    token = _login(client)
    cid = _create_contract(client, token, "Decision Contract")
    flag_resp = client.post(
        f"/contracts/{cid}/flags",
        json={"reason": "needs review"},
        headers=_auth(token),
    )
    flag_id = flag_resp.json()["id"]

    r = client.post(
        f"/flags/{flag_id}/decisions",
        json={"decision": "approve_with_changes", "reason": "ask for 12 months"},
        headers=_auth(token),
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["decided_by"] == "alice@example.com"
    assert body["decision"] == "approve_with_changes"
    assert body["reason"] == "ask for 12 months"
    assert body["flag_id"] == flag_id

    with TestSession() as session:
        flag = session.get(ReviewFlag, flag_id)
        assert flag.status == "closed"
        decisions = list(session.scalars(select(Decision).where(Decision.flag_id == flag_id)))
        assert len(decisions) == 1


def test_record_decision_unknown_flag_404(env):
    client, _ = env
    token = _login(client)
    r = client.post(
        "/flags/9999/decisions",
        json={"decision": "reject"},
        headers=_auth(token),
    )
    assert r.status_code == 404


def test_record_decision_requires_auth_401(env):
    client, _ = env
    r = client.post("/flags/1/decisions", json={"decision": "reject"})
    assert r.status_code == 401


def test_reviews_write_audit_logs(env):
    client, TestSession = env
    token = _login(client)
    cid = _create_contract(client, token, "Audit Contract")
    v1 = "1. Payment\nThe Buyer shall pay within 30 days.\n"
    v2 = "1. Payment\nThe Buyer shall pay within 60 days.\n"
    _upload(client, token, cid, "v1.txt", v1.encode())
    _upload(client, token, cid, "v2.txt", v2.encode())

    client.get(
        f"/contracts/{cid}/compare",
        params={"from_version": 1, "to_version": 2},
        headers=_auth(token),
    )
    flag_resp = client.post(
        f"/contracts/{cid}/flags",
        json={"reason": "check"},
        headers=_auth(token),
    )
    flag_id = flag_resp.json()["id"]
    client.post(
        f"/flags/{flag_id}/decisions",
        json={"decision": "close"},
        headers=_auth(token),
    )

    with TestSession() as session:
        tools = sorted(session.scalars(select(AuditLog.tool)).all())
        for tool in ("compare", "create_flag", "record_decision"):
            assert tool in tools, f"missing audit tool {tool}"
