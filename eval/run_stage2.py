"""Stage 2 end-to-end API evaluation (Stage 2 closure, issue #40).

Drives the full Stage 2 flow through FastAPI TestClient against a temp
SQLite DB, checks every step, writes eval/results/stage2-{timestamp}.json.

Handbook Page 6: "eval/results/ - The numbers from every evaluation run,
with date and settings".
"""

from __future__ import annotations

import json
import tempfile
from datetime import datetime
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db import get_db
from app.main import app
from app.models import AuditLog, ReviewFlag, User
from app.security import hash_password
from app.settings import get_settings

REPO_ROOT = Path(__file__).parent.parent
ALEMBIC_INI = REPO_ROOT / "alembic.ini"
RESULTS_DIR = Path(__file__).parent / "results"
NDA_PATH = REPO_ROOT / "data" / "nda_sample.txt"

NDA_V2_TEXT = (
    "MUTUAL NON-DISCLOSURE AGREEMENT\n\n"
    "This Agreement is made on 2027-01-01 between Acme Corp (\"Disclosing Party\") "
    "and Beta Ltd (\"Receiving Party\").\n\n"
    "1. Confidential Information means any non-public information shared between the parties.\n"
    "2. The Receiving Party shall keep all Confidential Information secret.\n"
    "3. The Receiving Party shall not disclose Confidential Information to any third party.\n"
    "4. This Agreement remains in force for three (3) years from the Effective Date.\n"
    "5. Either party may terminate this Agreement with sixty (60) days written notice.\n"
    "6. This Agreement is governed by the laws of England and Wales.\n"
)


def _login(client: TestClient) -> tuple[str, dict]:
    r = client.post(
        "/auth/login", json={"email": "alice@example.com", "password": "secret123"}
    )
    return r.json().get("access_token", ""), {
        "status": r.status_code,
        "has_token": bool(r.json().get("access_token")),
    }


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _blank_pdf_bytes() -> bytes:
    import io

    from pypdf import PdfWriter

    w = PdfWriter()
    w.add_blank_page(width=200, height=200)
    w.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def run() -> dict:
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "stage2_eval.db"
        import os

        os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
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

        def override_get_db():
            db = TestSession()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        try:
            client = TestClient(app)
            token, login_info = _login(client)
            check("login_returns_token", login_info["status"] == 200 and login_info["has_token"])
            headers = _auth(token)

            r = client.post("/contracts", json={"title": "Eval NDA"}, headers=headers)
            check("create_contract_201", r.status_code == 201)
            contract_id = r.json()["id"]

            r = client.post(
                f"/contracts/{contract_id}/documents",
                files={"file": ("nda_v1.txt", NDA_PATH.read_bytes(), "text/plain")},
                headers=headers,
            )
            body = r.json()
            check(
                "upload_nda_v1_extracted",
                r.status_code == 201
                and body.get("status") == "extracted"
                and body.get("clauses_saved") == 7
                and body.get("values_saved") == 4
                and body.get("definitions_saved") == 1,
            )

            r = client.post(
                f"/contracts/{contract_id}/documents",
                files={"file": ("nda_v2.txt", NDA_V2_TEXT.encode(), "text/plain")},
                headers=headers,
            )
            check("upload_nda_v2_version_2", r.status_code == 201 and r.json().get("version") == 2)

            r = client.get(
                f"/contracts/{contract_id}/clauses/search",
                params={"q": "Confidential"},
                headers=headers,
            )
            check("search_in_contract_found", r.status_code == 200 and len(r.json()) >= 1)

            r = client.get("/clauses/search", params={"q": "Confidential"}, headers=headers)
            check("search_across_contracts_found", r.status_code == 200 and len(r.json()) >= 1)

            r = client.get(
                f"/contracts/{contract_id}/compare",
                params={"from_version": 1, "to_version": 2},
                headers=headers,
            )
            kinds = {c["kind"] for c in r.json()} if r.status_code == 200 else set()
            check("compare_found_changed", r.status_code == 200 and "changed" in kinds)

            r = client.post(
                f"/contracts/{contract_id}/flags",
                json={"reason": "eval flag", "severity": "medium"},
                headers=headers,
            )
            check("create_flag_201_open", r.status_code == 201 and r.json().get("status") == "open")
            flag_id = r.json()["id"]

            r = client.post(
                f"/flags/{flag_id}/decisions",
                json={"decision": "approve_with_changes", "reason": "eval decision"},
                headers=headers,
            )
            dec = r.json()
            check(
                "record_decision_closes_flag",
                r.status_code == 201
                and dec.get("decided_by") == "alice@example.com"
                and dec.get("decision") == "approve_with_changes",
            )

            r = client.post("/contracts", json={"title": "Scan Contract"}, headers=headers)
            scan_cid = r.json()["id"]
            r = client.post(
                f"/contracts/{scan_cid}/documents",
                files={"file": ("scan.pdf", _blank_pdf_bytes(), "application/pdf")},
                headers=headers,
            )
            check(
                "scan_pdf_needs_hand_check",
                r.status_code == 201 and r.json().get("status") == "needs_hand_check",
            )

            with TestSession() as session:
                tools = set(session.scalars(select(AuditLog.tool)).all())
                check(
                    "audit_logs_written",
                    {"upload", "compare", "create_flag", "record_decision"}.issubset(tools),
                )
                flag = session.get(ReviewFlag, flag_id)
                check("flag_closed_in_db", flag is not None and flag.status == "closed")
        finally:
            app.dependency_overrides.clear()
            engine.dispose()
            get_settings.cache_clear()

    passed = sum(1 for c in checks if c["passed"])
    result = {
        "meta": {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "stage": "stage-2",
            "flow_checks": len(checks),
        },
        "checks": checks,
        "passed_count": passed,
        "total": len(checks),
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_path = RESULTS_DIR / f"stage2-{ts}.json"
    out_path.write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
    return result


def main() -> int:
    result = run()
    for c in result["checks"]:
        mark = "PASS" if c["passed"] else "FAIL"
        print(f"[{mark}] {c['name']}")
    print(f"{result['passed_count']}/{result['total']} checks passed")
    return 0 if result["passed_count"] == result["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
