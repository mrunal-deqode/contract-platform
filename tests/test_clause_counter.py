"""Tests for reader.clause_counter."""

from pathlib import Path

from reader.clause_counter import count_clauses

NDA_PATH = Path(__file__).parent.parent / "data" / "nda_sample.txt"


def test_nda_has_six_clauses():
    text = NDA_PATH.read_text(encoding="utf-8")
    assert count_clauses(text) == 7  # INTENTIONALLY BROKEN for CI failure test


def test_clause_number_mid_sentence_is_not_counted():
    text = "1. First clause.\nSee clause 9.2 for details.\n2. Second clause.\n"
    assert count_clauses(text) == 2


def test_empty_text_has_zero_clauses():
    assert count_clauses("") == 0
