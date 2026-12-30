"""Tests for data.generate (synthetic contract generator)."""

from pathlib import Path

from data.generate import (
    AMENDED_DIR,
    AMENDMENTS_DIR,
    CONTRACTS_DIR,
    main,
)
from extract.rules import extract_all
from reader.clause_splitter import split_clauses
from reader.pdf_reader import PdfDocumentReader
from reader.text_reader import TextReader


def _generate():
    main()


def test_generator_is_deterministic():
    _generate()
    first = (CONTRACTS_DIR / "C001.txt").read_text(encoding="utf-8")
    _generate()
    second = (CONTRACTS_DIR / "C001.txt").read_text(encoding="utf-8")
    assert first == second


def test_counts_60_contracts_20_amendments():
    _generate()
    contracts = list(CONTRACTS_DIR.glob("C*.txt"))
    amendments = list(AMENDMENTS_DIR.glob("A*.txt"))
    amended = list(AMENDED_DIR.glob("*_amended_*.txt"))
    assert len(contracts) == 60
    assert len(amendments) == 20
    assert len(amended) == 20


def test_missing_date_in_difficult_case_2():
    _generate()
    text = (CONTRACTS_DIR / "C060.txt").read_text(encoding="utf-8")
    assert "This Agreement is made between" in text
    assert "made on" not in text
    d = TextReader().read(CONTRACTS_DIR / "C060.txt")
    clauses = split_clauses(d)
    values = extract_all(clauses)
    assert not any(v.field == "date" for v in values)


def test_scan_pdf_needs_hand_check():
    _generate()
    pdf_path = CONTRACTS_DIR / "scan_contract.pdf"
    assert pdf_path.exists()
    d = PdfDocumentReader().read(pdf_path)
    assert d.page_count == 2
    assert d.needs_hand_check is True


def test_amendment_has_old_and_new_values():
    _generate()
    text = (AMENDMENTS_DIR / "A001.txt").read_text(encoding="utf-8")
    assert "thirty (30) days" in text
    assert "sixty (60) days" in text


def test_amended_contract_has_amendment_marker():
    _generate()
    amended_files = list(AMENDED_DIR.glob("*_amended_*.txt"))
    assert amended_files
    text = amended_files[0].read_text(encoding="utf-8")
    assert "[AMENDED by A" in text
