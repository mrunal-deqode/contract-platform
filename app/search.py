"""Keyword search endpoints for clauses (Stage 2, issue #32).

Handbook Page 1 Stage 2: "search"; Page 5: "Keyword search: rank-bm25, or
PostgreSQL full-text search". Simplest version first: case-insensitive
substring match (handbook Page 3: build the simplest version that works).
BM25/full-text can replace this when search quality is measured as weak.

Handbook Page 4: "Check permission twice: before searching..." and the
document reader must not show contracts without access.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import check_permission, get_current_user
from app.db import get_db
from app.models import Clause, Contract, Document, User
from app.schemas import ClauseSearchResult

router = APIRouter(tags=["search"])


def _escape_like(q: str) -> str:
    """Escape % and _ so they are literal in a LIKE pattern."""
    return q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _like_pattern(q: str) -> str:
    return f"%{_escape_like(q.lower())}%"


@router.get("/contracts/{contract_id}/clauses/search", response_model=list[ClauseSearchResult])
def search_clauses_in_contract(
    contract_id: int,
    q: str = Query(..., min_length=1),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[ClauseSearchResult]:
    contract = db.get(Contract, contract_id)
    if contract is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="contract not found")
    if not check_permission(user, contract):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="permission denied")

    pattern = _like_pattern(q)
    stmt = (
        select(Clause, Document)
        .join(Document, Clause.document_id == Document.id)
        .where(Document.contract_id == contract_id)
        .where(
            func.lower(Clause.text).like(pattern, escape="\\")
            | func.lower(func.coalesce(Clause.title, "")).like(pattern, escape="\\")
        )
        .order_by(Document.version.desc(), Clause.id.asc())
    )
    rows = db.execute(stmt).all()
    return [
        ClauseSearchResult(
            contract_id=contract_id,
            document_id=doc.id,
            version=doc.version,
            clause_id=cl.id,
            number=cl.number,
            title=cl.title,
            text=cl.text,
            page_from=cl.page_from,
            page_to=cl.page_to,
        )
        for cl, doc in rows
    ]


@router.get("/clauses/search", response_model=list[ClauseSearchResult])
def search_clauses_across_contracts(
    q: str = Query(..., min_length=1),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[ClauseSearchResult]:
    pattern = _like_pattern(q)
    stmt = (
        select(Clause, Document, Contract)
        .join(Document, Clause.document_id == Document.id)
        .join(Contract, Document.contract_id == Contract.id)
        .where(
            func.lower(Clause.text).like(pattern, escape="\\")
            | func.lower(func.coalesce(Clause.title, "")).like(pattern, escape="\\")
        )
        .order_by(Contract.id.asc(), Document.version.desc(), Clause.id.asc())
    )
    rows = db.execute(stmt).all()
    results: list[ClauseSearchResult] = []
    for cl, doc, contract in rows:
        if not check_permission(user, contract):
            continue
        results.append(
            ClauseSearchResult(
                contract_id=contract.id,
                document_id=doc.id,
                version=doc.version,
                clause_id=cl.id,
                number=cl.number,
                title=cl.title,
                text=cl.text,
                page_from=cl.page_from,
                page_to=cl.page_to,
            )
        )
    return results
