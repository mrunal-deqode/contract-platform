"""Tests for extract.rules (rule-based extraction with proof)."""

from pathlib import Path

from extract.rules import ExtractedValue, extract_all
from reader.base import DocumentText, PageText
from reader.clause_splitter import Clause, split_clauses
from reader.text_reader import TextReader

NDA_PATH = Path(__file__).parent.parent / "data" / "nda_sample.txt"


def _clause(text: str, number: str = "1") -> Clause:
    return Clause(number=number, title="", text=text, page_from=1, page_to=1)


def test_extract_periods_word_and_digits():
    values = extract_all([_clause("Either party may end with thirty (30) days written notice.")])
    periods = [v for v in values if v.field == "notice_days"]
    assert len(periods) == 1
    assert periods[0].value == "30"
    assert periods[0].proof == "thirty (30) days"


def test_extract_periods_word_digit_mismatch_skipped():
    values = extract_all([_clause("Either party may end with thirty (60) days written notice.")])
    assert values == []


def test_extract_periods_plain_digits():
    values = extract_all([_clause("Either party may end with 60 days written notice.")])
    periods = [v for v in values if v.field == "notice_days"]
    assert len(periods) == 1
    assert periods[0].value == "60"


def test_extract_amount_with_currency_code():
    values = extract_all([_clause("The Buyer shall pay GBP 50,000 within 30 days of invoice.")])
    amounts = [v for v in values if v.field == "amount"]
    assert len(amounts) == 1
    assert amounts[0].value == "50000"
    assert amounts[0].proof == "GBP 50,000"


def test_extract_amount_with_symbol():
    values = extract_all([_clause("The Buyer shall pay £50,000 on delivery.")])
    amounts = [v for v in values if v.field == "amount"]
    assert len(amounts) == 1
    assert amounts[0].value == "50000"


def test_bare_number_is_not_an_amount():
    values = extract_all([_clause("Either party may end with 30 days written notice.")])
    amounts = [v for v in values if v.field == "amount"]
    assert amounts == []


def test_extract_date_dmy():
    values = extract_all([_clause("This Agreement is made on 1st August, 2026 between the parties.")])
    dates = [v for v in values if v.field == "date"]
    assert len(dates) == 1
    assert dates[0].value == "2026-08-01"
    assert dates[0].original_text == "1st August, 2026"


def test_extract_date_iso():
    values = extract_all([_clause("This Agreement is made on 2026-08-01.")])
    dates = [v for v in values if v.field == "date"]
    assert len(dates) == 1
    assert dates[0].value == "2026-08-01"


def test_ambiguous_date_is_skipped():
    values = extract_all([_clause("This Agreement is made on 03/04/2026.")])
    dates = [v for v in values if v.field == "date"]
    assert dates == []


def test_extract_parties_from_preamble():
    d = TextReader().read(NDA_PATH)
    clauses = split_clauses(d)
    values = extract_all(clauses)
    parties = {v.field: v.value for v in values if v.field.startswith("party_")}
    assert parties["party_disclosing_party"] == "Acme Corp"
    assert parties["party_receiving_party"] == "Beta Ltd"


def test_proof_span_matches_clause_text():
    d = TextReader().read(NDA_PATH)
    clauses = split_clauses(d)
    by_number = {c.number: c for c in clauses}
    values = extract_all(clauses)
    assert values, "expected at least one extracted value"
    for v in values:
        clause = by_number[v.clause_number]
        assert clause.text[v.span_start:v.span_end] == v.proof


def test_nda_full_extraction():
    d = TextReader().read(NDA_PATH)
    clauses = split_clauses(d)
    values = extract_all(clauses)
    fields = sorted(v.field for v in values)
    assert fields == [
        "notice_days",
        "party_disclosing_party",
        "party_receiving_party",
        "term_years",
    ]
    by_field = {v.field: v for v in values}
    assert by_field["notice_days"].value == "30"
    assert by_field["notice_days"].clause_number == "5"
    assert by_field["term_years"].value == "3"
    assert by_field["term_years"].clause_number == "4"


def test_extract_amount_without_space_between_code_and_number():
    values = extract_all([_clause("The Client shall pay GBP250000 within 30 days of invoice.")])
    amounts = [v for v in values if v.field == "amount"]
    assert len(amounts) == 1
    assert amounts[0].value == "250000"
    assert amounts[0].proof == "GBP250000"


def test_extract_amount_without_space_with_symbol():
    values = extract_all([_clause("The Buyer shall pay £50000 on delivery.")])
    amounts = [v for v in values if v.field == "amount"]
    assert len(amounts) == 1
    assert amounts[0].value == "50000"
    assert amounts[0].proof == "£50000"
