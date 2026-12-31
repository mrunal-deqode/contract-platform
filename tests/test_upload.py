"""Tests for contract creation and document upload (Stage 2, issue #31)."""

from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.db import get_db
from app.main import app
from app.models import AuditLog, Clause, Contract, Definition, Document, ExtractedValue, User
from app.security import hash_password
from app.settings import get_settings

REPO_ROOT = Path(__file__).parent.parent
ALEMBIC_INI = REPO_ROOT / "alembic.ini"
NDA_PATH = REPO_ROOT / "data" / "nda_sample.txt"


@pytest.fixture
def env(tmp_path, monkeypatch):
    db_path = tmp_path / "upload_test.db"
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


def _create_contract(client: TestClient, token: str, title: str = "Test Contract") -> int:
    r = client.post(
        "/contracts",
        json={"title": title, "type": "supply_agreement", "supplier": "Acme Corp"},
        headers=_auth(token),
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _blank_pdf_bytes() -> bytes:
    import io

    w = PdfWriter()
    w.add_blank_page(width=200, height=200)
    w.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def test_create_contract_returns_201(env):
    client, _ = env
    token = _login(client)
    r = client.post(
        "/contracts",
        json={"title": "Acme Supply", "type": "supply_agreement", "supplier": "Acme Corp"},
        headers=_auth(token),
    )
    assert r.status_code == 201
    body = r.json()
    assert body["id"] > 0
    assert body["title"] == "Acme Supply"
    assert body["status"] == "uploaded"


def test_create_contract_requires_auth(env):
    client, _ = env
    r = client.post("/contracts", json={"title": "No Auth"})
    assert r.status_code == 401


def test_upload_nda_txt_saves_clauses_and_values(env):
    client, TestSession = env
    token = _login(client)
    contract_id = _create_contract(client, token, "NDA Contract")

    nda_bytes = NDA_PATH.read_bytes()
    r = client.post(
        f"/contracts/{contract_id}/documents",
        files={"file": ("nda_sample.txt", nda_bytes, "text/plain")},
        headers=_auth(token),
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "extracted"
    assert body["needs_hand_check"] is False
    assert body["clauses_saved"] == 7
    assert body["values_saved"] == 4
    assert body["definitions_saved"] == 1

    with TestSession() as session:
        contract = session.get(Contract, contract_id)
        assert contract.status == "extracted"
        docs = list(session.scalars(select(Document).where(Document.contract_id == contract_id)))
        assert len(docs) == 1 and docs[0].version == 1
        clauses = list(session.scalars(select(Clause).where(Clause.document_id == docs[0].id)))
        assert len(clauses) == 7
        values = list(session.scalars(select(ExtractedValue).where(ExtractedValue.document_id == docs[0].id)))
        assert len(values) == 4
        defs = list(session.scalars(select(Definition).where(Definition.document_id == docs[0].id)))
        assert len(defs) == 1


def test_upload_pdf_saves_document(env):
    client, TestSession = env
    token = _login(client)
    contract_id = _create_contract(client, token, "PDF Contract")

    # Generate a readable PDF inline via fpdf2
    import io
    from fpdf import FPDF

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.cell(0, 10, "1. Payment")
    pdf.ln(10)
    pdf.cell(0, 10, "The Buyer shall pay GBP50000 within 30 days of invoice.")
    buf = io.BytesIO()
    pdf.output(buf)
    pdf_bytes = buf.getvalue()

    r = client.post(
        f"/contracts/{contract_id}/documents",
        files={"file": ("sample.pdf", pdf_bytes, "application/pdf")},
        headers=_auth(token),
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["pages"] == 1
    assert body["clauses_saved"] >= 1

    with TestSession() as session:
        docs = list(session.scalars(select(Document).where(Document.contract_id == contract_id)))
        assert len(docs) == 1


def test_upload_scan_pdf_sets_needs_hand_check(env):
    client, TestSession = env
    token = _login(client)
    contract_id = _create_contract(client, token, "Scan Contract")

    r = client.post(
        f"/contracts/{contract_id}/documents",
        files={"file": ("scan.pdf", _blank_pdf_bytes(), "application/pdf")},
        headers=_auth(token),
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "needs_hand_check"
    assert body["needs_hand_check"] is True
    assert body["clauses_saved"] == 0


def test_upload_without_auth_401(env):
    client, _ = env
    r = client.post(
        "/contracts/1/documents",
        files={"file": ("x.txt", b"hello", "text/plain")},
    )
    assert r.status_code == 401


def test_upload_to_unknown_contract_404(env):
    client, _ = env
    token = _login(client)
    r = client.post(
        "/contracts/9999/documents",
        files={"file": ("nda_sample.txt", NDA_PATH.read_bytes(), "text/plain")},
        headers=_auth(token),
    )
    assert r.status_code == 404


def test_upload_unsupported_extension_400(env):
    client, _ = env
    token = _login(client)
    contract_id = _create_contract(client, token)
    r = client.post(
        f"/contracts/{contract_id}/documents",
        files={"file": ("virus.exe", b"MZ...", "application/octet-stream")},
        headers=_auth(token),
    )
    assert r.status_code == 400


def test_upload_idempotent_same_hash_returns_existing(env):
    client, TestSession = env
    token = _login(client)
    contract_id = _create_contract(client, token)
    nda_bytes = NDA_PATH.read_bytes()

    r1 = client.post(
        f"/contracts/{contract_id}/documents",
        files={"file": ("nda_sample.txt", nda_bytes, "text/plain")},
        headers=_auth(token),
    )
    assert r1.status_code == 201
    doc_id_1 = r1.json()["id"]

    r2 = client.post(
        f"/contracts/{contract_id}/documents",
        files={"file": ("nda_sample.txt", nda_bytes, "text/plain")},
        headers=_auth(token),
    )
    assert r2.status_code == 201
    assert r2.json()["id"] == doc_id_1

    with TestSession() as session:
        docs = list(session.scalars(select(Document).where(Document.contract_id == contract_id)))
        assert len(docs) == 1


def test_upload_different_file_creates_new_version(env):
    client, TestSession = env
    token = _login(client)
    contract_id = _create_contract(client, token)
    nda_bytes = NDA_PATH.read_bytes()

    r1 = client.post(
        f"/contracts/{contract_id}/documents",
        files={"file": ("nda_sample.txt", nda_bytes, "text/plain")},
        headers=_auth(token),
    )
    assert r1.status_code == 201
    assert r1.json()["version"] == 1

    supply_bytes = (REPO_ROOT / "data" / "templates" / "supply_agreement.txt").read_bytes()
    supply_filled = supply_bytes.replace(b"{", b"X").replace(b"}", b"X")
    r2 = client.post(
        f"/contracts/{contract_id}/documents",
        files={"file": ("supply.txt", supply_filled, "text/plain")},
        headers=_auth(token),
    )
    assert r2.status_code == 201
    assert r2.json()["version"] == 2

    with TestSession() as session:
        docs = list(session.scalars(select(Document).where(Document.contract_id == contract_id)))
        assert sorted(d.version for d in docs) == [1, 2]


def test_upload_writes_audit_log(env):
    client, TestSession = env
    token = _login(client)
    contract_id = _create_contract(client, token)

    r = client.post(
        f"/contracts/{contract_id}/documents",
        files={"file": ("nda_sample.txt", NDA_PATH.read_bytes(), "text/plain")},
        headers=_auth(token),
    )
    assert r.status_code == 201

    with TestSession() as session:
        logs = list(session.scalars(select(AuditLog).where(AuditLog.tool == "upload")))
        assert len(logs) == 1
        log = logs[0]
        assert log.actor == "alice@example.com"
        assert log.duration_ms is not None and log.duration_ms >= 0
        assert log.arguments_hash is not None


def test_upload_parent_clause_mapping(env):
    client, TestSession = env
    token = _login(client)
    contract_id = _create_contract(client, token)

    text = (
        "1. Termination\n"
        "1.1 Either party may end this Agreement.\n"
        "(a) with notice.\n"
        "(b) without notice.\n"
        "2. Payment\n"
    )
    r = client.post(
        f"/contracts/{contract_id}/documents",
        files={"file": ("nested.txt", text.encode(), "text/plain")},
        headers=_auth(token),
    )
    assert r.status_code == 201

    with TestSession() as session:
        doc = session.scalar(select(Document).where(Document.contract_id == contract_id))
        clauses = list(session.scalars(select(Clause).where(Clause.document_id == doc.id)))
        by_number = {c.number: c for c in clauses}
        assert by_number["1.1"].parent_id == by_number["1"].id
        assert by_number["(a)"].parent_id == by_number["1.1"].id
        assert by_number["(b)"].parent_id == by_number["1.1"].id
        assert by_number["2"].parent_id is None
