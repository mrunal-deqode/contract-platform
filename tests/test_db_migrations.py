"""Tests for database migrations and ORM models (Stage 2, issue #29)."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models import Clause, Contract, Document
from app.settings import get_settings

REPO_ROOT = Path(__file__).parent.parent
ALEMBIC_INI = REPO_ROOT / "alembic.ini"


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """Fresh SQLite DB per test, migrated with alembic upgrade head."""
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    get_settings.cache_clear()

    cfg = Config(str(ALEMBIC_INI))
    cfg.set_main_option("script_location", str(REPO_ROOT / "migrations"))
    command.upgrade(cfg, "head")

    engine = create_engine(f"sqlite:///{db_path}")
    yield engine
    engine.dispose()
    get_settings.cache_clear()


def test_migration_creates_all_ten_tables(temp_db):
    from sqlalchemy import inspect

    inspector = inspect(temp_db)
    tables = set(inspector.get_table_names())
    expected = {
        "contracts", "documents", "clauses", "definitions", "extracted_values",
        "clause_changes", "playbook_positions", "review_flags", "decisions",
        "audit_log",
    }
    assert expected.issubset(tables)


def test_insert_contract_document_clause_roundtrip(temp_db):
    with Session(temp_db) as session:
        contract = Contract(
            title="Test Contract",
            type="supply_agreement",
            supplier="Acme Corp",
            country="England and Wales",
            department="Procurement",
            status="uploaded",
        )
        session.add(contract)
        session.flush()

        document = Document(
            contract_id=contract.id,
            version=1,
            kind="original",
            file_hash="abc123",
            pages=10,
        )
        session.add(document)
        session.flush()

        clause = Clause(
            document_id=document.id,
            number="1",
            title="Payment",
            text="The Buyer shall pay within 30 days.",
            page_from=1,
            page_to=1,
        )
        session.add(clause)
        session.commit()

        assert contract.id is not None
        assert contract.created_at is not None
        assert contract.updated_at is not None
        assert document.contract_id == contract.id
        assert clause.document_id == document.id
        assert clause.parent_id is None


def test_timestamps_are_set_on_every_table(temp_db):
    from sqlalchemy import inspect

    inspector = inspect(temp_db)
    for table_name in inspector.get_table_names():
        if table_name == "alembic_version":
            continue
        columns = {c["name"] for c in inspector.get_columns(table_name)}
        assert "created_at" in columns, f"{table_name} missing created_at"
        assert "updated_at" in columns, f"{table_name} missing updated_at"
