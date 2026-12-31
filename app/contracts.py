"""Contract creation and document upload endpoints (Stage 2, issue #31).

Handbook Page 4 diagram: Upload -> FastAPI (checks, access) -> Reading job ->
Extraction -> Proof check. Handbook Page 4: "Check permission twice" and
"Leave a trail".
"""

from __future__ import annotations

import hashlib
import tempfile
import time
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import check_permission, get_current_user
from app.db import get_db
from app.models import (
    AuditLog,
    Clause,
    Contract,
    Definition,
    Document,
    ExtractedValue,
    User,
)
from app.pipeline import run_pipeline
from app.schemas import ContractCreate, ContractOut, DocumentOut

router = APIRouter(prefix="/contracts", tags=["contracts"])


@router.post("", response_model=ContractOut, status_code=status.HTTP_201_CREATED)
def create_contract(
    payload: ContractCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Contract:
    contract = Contract(
        title=payload.title,
        type=payload.type,
        supplier=payload.supplier,
        country=payload.country,
        department=payload.department,
        status="uploaded",
    )
    db.add(contract)
    db.commit()
    db.refresh(contract)
    return contract


@router.post(
    "/{contract_id}/documents",
    response_model=DocumentOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    contract_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> DocumentOut:
    started = time.perf_counter()

    contract = db.get(Contract, contract_id)
    if contract is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="contract not found")

    if not check_permission(user, contract):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="permission denied")

    data = await file.read()
    file_hash = hashlib.sha256(data).hexdigest()

    existing = db.scalar(
        select(Document).where(
            Document.contract_id == contract_id, Document.file_hash == file_hash
        )
    )
    if existing is not None:
        duration_ms = int((time.perf_counter() - started) * 1000)
        db.add(
            AuditLog(
                request_id=uuid.uuid4().hex[:12],
                actor=user.email,
                tool="upload_idempotent",
                arguments_hash=file_hash,
                result=f"returned existing document {existing.id}",
                duration_ms=duration_ms,
            )
        )
        db.commit()
        return DocumentOut(
            id=existing.id,
            contract_id=existing.contract_id,
            version=existing.version,
            kind=existing.kind,
            file_hash=existing.file_hash,
            pages=existing.pages,
            needs_hand_check=contract.status == "needs_hand_check",
            status=contract.status,
            clauses_saved=0,
            values_saved=0,
            definitions_saved=0,
            values_rejected=0,
        )

    suffix = Path(file.filename or "").suffix
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(data)
            tmp_path = Path(tmp.name)
        result = run_pipeline(tmp_path)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    finally:
        if tmp_path is not None and tmp_path.exists():
            tmp_path.unlink()

    max_version = db.scalar(
        select(func.max(Document.version)).where(Document.contract_id == contract_id)
    )
    version = (max_version or 0) + 1

    document = Document(
        contract_id=contract_id,
        version=version,
        kind="original",
        file_hash=file_hash,
        pages=result.document.page_count,
    )
    db.add(document)
    db.flush()

    number_to_id: dict[str, int] = {}
    for cl in result.clauses:
        db_clause = Clause(
            document_id=document.id,
            number=cl.number,
            title=cl.title,
            text=cl.text,
            page_from=cl.page_from,
            page_to=cl.page_to,
            parent_id=None,
        )
        db.add(db_clause)
    db.flush()
    for cl in result.clauses:
        db_clause = db.scalar(
            select(Clause).where(
                Clause.document_id == document.id, Clause.number == cl.number
            )
        )
        if db_clause is not None:
            number_to_id[cl.number] = db_clause.id
    for cl in result.clauses:
        if cl.parent_id and cl.parent_id in number_to_id:
            db_clause = db.get(Clause, number_to_id[cl.number])
            if db_clause is not None:
                db_clause.parent_id = number_to_id[cl.parent_id]

    for v in result.valid_values:
        db.add(
            ExtractedValue(
                document_id=document.id,
                field=v.field,
                value=v.value,
                clause_id=number_to_id.get(v.clause_number),
                span_start=v.span_start,
                span_end=v.span_end,
                method=v.method,
                checked=False,
            )
        )

    for d in result.definitions:
        db.add(
            Definition(
                document_id=document.id,
                term=d.term,
                meaning=d.meaning,
                clause_id=number_to_id.get(d.clause_number),
            )
        )

    contract.status = "needs_hand_check" if result.document.needs_hand_check else "extracted"

    duration_ms = int((time.perf_counter() - started) * 1000)
    db.add(
        AuditLog(
            request_id=uuid.uuid4().hex[:12],
            actor=user.email,
            tool="upload",
            arguments_hash=file_hash,
            result=(
                f"document {document.id} saved: {len(result.clauses)} clauses, "
                f"{len(result.valid_values)} values, {len(result.definitions)} definitions, "
                f"{len(result.rejected_values)} rejected"
            ),
            duration_ms=duration_ms,
        )
    )
    db.commit()
    db.refresh(document)

    return DocumentOut(
        id=document.id,
        contract_id=document.contract_id,
        version=document.version,
        kind=document.kind,
        file_hash=document.file_hash,
        pages=document.pages,
        needs_hand_check=result.document.needs_hand_check,
        status=contract.status,
        clauses_saved=len(result.clauses),
        values_saved=len(result.valid_values),
        definitions_saved=len(result.definitions),
        values_rejected=len(result.rejected_values),
    )
