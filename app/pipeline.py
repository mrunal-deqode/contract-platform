"""Run the Stage 1 pipeline on a file: reader -> splitter -> extractor -> proof -> definitions.

Handbook Stage 2, issue #31: upload endpoint runs the Stage 1 pipeline and
saves clauses + extracted_values (handbook Page 4 diagram).

Pure function: no FastAPI, no database. Reusable by the upload endpoint and
by later stages.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from extract.definitions import DefinedTerm, find_definitions
from extract.proof import filter_valid
from extract.rules import ExtractedValue, extract_all
from reader.base import DocumentReader, DocumentText
from reader.clause_splitter import Clause, split_clauses
from reader.docx_reader import DocxDocumentReader
from reader.pdf_reader import PdfDocumentReader
from reader.text_reader import TextReader


@dataclass
class PipelineResult:
    document: DocumentText
    clauses: list[Clause]
    valid_values: list[ExtractedValue]
    rejected_values: list[ExtractedValue]
    definitions: list[DefinedTerm]


def _reader_for(path: Path) -> DocumentReader:
    suffix = path.suffix.lower()
    if suffix == ".txt":
        return TextReader()
    if suffix == ".pdf":
        return PdfDocumentReader()
    if suffix == ".docx":
        return DocxDocumentReader()
    raise ValueError(f"unsupported file type: {suffix}")


def run_pipeline(path: str | Path) -> PipelineResult:
    """Read, split, extract, proof-check and find definitions for one file."""
    path = Path(path)
    reader = _reader_for(path)
    document = reader.read(path)
    clauses = split_clauses(document)
    all_values = extract_all(clauses)
    by_number = {c.number: c for c in clauses}
    valid, rejected = filter_valid(all_values, by_number)
    definitions = find_definitions(clauses)
    return PipelineResult(
        document=document,
        clauses=clauses,
        valid_values=valid,
        rejected_values=rejected,
        definitions=definitions,
    )
