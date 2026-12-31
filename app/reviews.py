"""Compare versions, review flags and human decisions (Stage 2, issue #33).

Handbook Page 1 Stage 2: "compare".
Handbook Page 4: "Review service — records decision, person and reason;
must not accept a decision from a tool" and "The agent has no approve tool".
"""

from __future__ import annotations

import time
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import check_permission, get_current_user
from app.db import get_db
from app.models import AuditLog, Clause, Contract, Decision, Document, ReviewFlag, User
from app.schemas import (
    ClauseChangeOut,
    DecisionCreate,
    DecisionOut,
    FlagCreate,
    FlagOut,
)
from reader.clause_splitter import Clause as Stage1Clause
from versions.compare import compare_versions

router = APIRouter(tags=["reviews"])


def _to_stage1_clauses(db_clauses: list[Clause]) -> list[Stage1Clause]:
    """Convert DB Clause rows to Stage 1 Clause dataclasses for compare_versions."""
    return [
        Stage1Clause(
            number=c.number,
            title=c.title or "",
            text=c.text,
            page_from=c.page_from or 1,
            page_to=c.page_to or 1,
            parent_id=None,
        )
        for c in db_clauses
    ]


def _audit(db: Session, user: User, tool: str, result: str, duration_ms: int) -> None:
    db.add(
        AuditLog(
            request_id=uuid.uuid4().hex[:12],
            actor=user.email,
            tool=tool,
            result=result,
            duration_ms=duration_ms,
        )
    )


@router.get("/contracts/{contract_id}/compare", response_model=list[ClauseChangeOut])
def compare_contract_versions(
    contract_id: int,
    from_version: int = Query(...),
    to_version: int = Query(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[ClauseChangeOut]:
    started = time.perf_counter()
    contract = db.get(Contract, contract_id)
    if contract is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="contract not found")
    if not check_permission(user, contract):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="permission denied")

    from_doc = db.scalar(
        select(Document).where(
            Document.contract_id == contract_id, Document.version == from_version
        )
    )
    to_doc = db.scalar(
        select(Document).where(
            Document.contract_id == contract_id, Document.version == to_version
        )
    )
    if from_doc is None or to_doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="document version not found")

    old_clauses = list(
        db.scalars(select(Clause).where(Clause.document_id == from_doc.id).order_by(Clause.id))
    )
    new_clauses = list(
        db.scalars(select(Clause).where(Clause.document_id == to_doc.id).order_by(Clause.id))
    )

    changes = compare_versions(
        _to_stage1_clauses(old_clauses),
        _to_stage1_clauses(new_clauses),
        from_version=str(from_version),
        to_version=str(to_version),
    )

    duration_ms = int((time.perf_counter() - started) * 1000)
    _audit(
        db,
        user,
        "compare",
        f"contract {contract_id} v{from_version}->v{to_version}: {len(changes)} changes",
        duration_ms,
    )
    db.commit()

    return [
        ClauseChangeOut(
            from_version=c.from_version,
            to_version=c.to_version,
            clause_number=c.clause_number,
            kind=c.kind,
            old_text=c.old_text,
            new_text=c.new_text,
            old_number=c.old_number,
        )
        for c in changes
    ]


@router.post(
    "/contracts/{contract_id}/flags",
    response_model=FlagOut,
    status_code=status.HTTP_201_CREATED,
)
def create_flag(
    contract_id: int,
    payload: FlagCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ReviewFlag:
    started = time.perf_counter()
    contract = db.get(Contract, contract_id)
    if contract is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="contract not found")
    if not check_permission(user, contract):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="permission denied")

    if payload.clause_id is not None:
        clause = db.get(Clause, payload.clause_id)
        if clause is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="clause not found")
        doc = db.get(Document, clause.document_id)
        if doc is None or doc.contract_id != contract_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="clause does not belong to this contract",
            )

    flag = ReviewFlag(
        contract_id=contract_id,
        version=payload.version,
        clause_id=payload.clause_id,
        reason=payload.reason,
        severity=payload.severity,
        status="open",
    )
    db.add(flag)
    db.flush()
    duration_ms = int((time.perf_counter() - started) * 1000)
    _audit(db, user, "create_flag", f"flag {flag.id} on contract {contract_id}", duration_ms)
    db.commit()
    db.refresh(flag)
    return flag


@router.post(
    "/flags/{flag_id}/decisions",
    response_model=DecisionOut,
    status_code=status.HTTP_201_CREATED,
)
def record_decision(
    flag_id: int,
    payload: DecisionCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Decision:
    started = time.perf_counter()
    flag = db.get(ReviewFlag, flag_id)
    if flag is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="flag not found")

    contract = db.get(Contract, flag.contract_id)
    if contract is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="contract not found")
    if not check_permission(user, contract):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="permission denied")

    decision = Decision(
        flag_id=flag.id,
        version=flag.version,
        decided_by=user.email,
        decision=payload.decision,
        reason=payload.reason,
    )
    db.add(decision)
    flag.status = "closed"
    db.flush()
    duration_ms = int((time.perf_counter() - started) * 1000)
    _audit(db, user, "record_decision", f"decision {decision.id} on flag {flag.id}", duration_ms)
    db.commit()
    db.refresh(decision)
    return decision
