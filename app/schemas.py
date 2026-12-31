"""Pydantic request/response schemas for Stage 2 endpoints (issue #31)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class ContractCreate(BaseModel):
    title: str
    type: str | None = None
    supplier: str | None = None
    country: str | None = None
    department: str | None = None


class ContractOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    type: str | None
    supplier: str | None
    country: str | None
    department: str | None
    status: str


class ClauseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int
    number: str
    title: str | None
    text: str
    page_from: int | None
    page_to: int | None


class ValueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int
    field: str
    value: str
    clause_id: int | None
    span_start: int | None
    span_end: int | None
    method: str
    checked: bool


class DefinitionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int
    term: str
    meaning: str
    clause_id: int | None


class DocumentOut(BaseModel):
    id: int
    contract_id: int
    version: int
    kind: str | None
    file_hash: str | None
    pages: int | None
    needs_hand_check: bool
    status: str
    clauses_saved: int
    values_saved: int
    definitions_saved: int
    values_rejected: int

class ClauseSearchResult(BaseModel):
    contract_id: int
    document_id: int
    version: int
    clause_id: int
    number: str
    title: str | None
    text: str
    page_from: int | None
    page_to: int | None

