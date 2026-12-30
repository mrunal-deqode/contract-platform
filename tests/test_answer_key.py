"""Tests for data.answer_key."""

import json
from pathlib import Path

from data.answer_key import ANSWER_KEY_PATH, build_answer_key
from data.generate import main as generate_main

REPO_ROOT = Path(__file__).parent.parent


def _regenerate_and_build() -> dict:
    generate_main()
    return build_answer_key()


def test_answer_key_has_60_contracts():
    key = _regenerate_and_build()
    assert len(key) == 60


def test_supply_contract_values_filtered_to_template_placeholders():
    key = _regenerate_and_build()
    c001 = key["C001"]
    assert c001["template"] == "supply_agreement.txt"
    assert c001["expected_clause_numbers"] == ["preamble", "1", "2", "3", "4", "5", "6"]
    assert c001["expected_clause_count"] == 7
    expected_keys = {
        "amount", "buyer", "country", "currency", "effective_date",
        "liability_months", "notice_days", "payment_days", "supplier", "term_years",
    }
    assert set(c001["values"].keys()) == expected_keys


def test_difficult_case_missing_date_and_document_order():
    key = _regenerate_and_build()
    c060 = key["C060"]
    assert c060["template"] == "difficult_cases.txt"
    assert c060["expected_clause_numbers"] == [
        "preamble", "1", "2", "3", "4", "5", "(a)", "(b)", "6",
    ]
    assert "effective_date" not in c060["values"]


def test_every_entry_has_required_fields():
    key = _regenerate_and_build()
    for cid, entry in key.items():
        assert "template" in entry, cid
        assert "values" in entry, cid
        assert "expected_clause_numbers" in entry, cid
        assert "expected_clause_count" in entry, cid
        assert entry["expected_clause_count"] == len(entry["expected_clause_numbers"])


def test_answer_key_file_is_written():
    _regenerate_and_build()
    assert ANSWER_KEY_PATH.exists()
    data = json.loads(ANSWER_KEY_PATH.read_text(encoding="utf-8"))
    assert len(data) == 60
