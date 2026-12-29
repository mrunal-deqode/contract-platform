"""Tests for extract.proof (proof check for extracted values)."""

from pathlib import Path

from extract.proof import filter_valid, proof_ok
from extract.rules import ExtractedValue, extract_all
from reader.clause_splitter import split_clauses
from reader.text_reader import TextReader

NDA_PATH = Path(__file__).parent.parent / "data" / "nda_sample.txt"


def _nda_values():
    d = TextReader().read(NDA_PATH)
    clauses = split_clauses(d)
    by_num = {c.number: c for c in clauses}
    values = extract_all(clauses)
    return values, by_num


def test_real_nda_values_pass_proof():
    values, by_num = _nda_values()
    assert values, "expected at least one extracted value"
    for v in values:
        assert proof_ok(v, by_num[v.clause_number].text) is True, v


def test_invented_value_fails_proof():
    _, by_num = _nda_values()
    clause = by_num["5"]
    invented = ExtractedValue(
        field="notice_days",
        value="90",
        original_text="(90) days",
        proof="(90) days",
        clause_number="5",
        page=1,
        span_start=0,
        span_end=9,
    )
    assert proof_ok(invented, clause.text) is False


def test_removing_proof_text_makes_check_fail():
    values, by_num = _nda_values()
    target = next(v for v in values if v.field == "notice_days")
    clause = by_num[target.clause_number]
    tampered = clause.text.replace(target.proof, "")
    assert proof_ok(target, tampered) is False


def test_span_out_of_range_fails():
    _, by_num = _nda_values()
    clause = by_num["5"]
    bad = ExtractedValue(
        field="notice_days",
        value="30",
        original_text="thirty (30) days",
        proof="thirty (30) days",
        clause_number="5",
        page=1,
        span_start=-1,
        span_end=17,
    )
    assert proof_ok(bad, clause.text) is False


def test_empty_proof_fails():
    _, by_num = _nda_values()
    clause = by_num["5"]
    bad = ExtractedValue(
        field="notice_days",
        value="30",
        original_text="",
        proof="",
        clause_number="5",
        page=1,
        span_start=0,
        span_end=0,
    )
    assert proof_ok(bad, clause.text) is False


def test_amount_with_commas_passes():
    text = "The Buyer shall pay GBP 50,000 within 30 days of invoice."
    item = ExtractedValue(
        field="amount",
        value="50000",
        original_text="GBP 50,000",
        proof="GBP 50,000",
        clause_number="1",
        page=1,
        span_start=20,
        span_end=30,
    )
    assert proof_ok(item, text) is True


def test_date_dmy_passes():
    text = "This Agreement is made on 1st August, 2026."
    item = ExtractedValue(
        field="date",
        value="2026-08-01",
        original_text="1st August, 2026",
        proof="1st August, 2026",
        clause_number="1",
        page=1,
        span_start=26,
        span_end=42,
    )
    assert proof_ok(item, text) is True


def test_date_wrong_value_fails():
    text = "This Agreement is made on 1st August, 2026."
    item = ExtractedValue(
        field="date",
        value="2026-08-02",
        original_text="1st August, 2026",
        proof="1st August, 2026",
        clause_number="1",
        page=1,
        span_start=26,
        span_end=42,
    )
    assert proof_ok(item, text) is False


def test_filter_valid_splits_good_and_bad():
    values, by_num = _nda_values()
    bad = ExtractedValue(
        field="notice_days",
        value="90",
        original_text="(90) days",
        proof="(90) days",
        clause_number="5",
        page=1,
        span_start=0,
        span_end=9,
    )
    valid, rejected = filter_valid(values + [bad], by_num)
    assert len(valid) == len(values)
    assert rejected == [bad]


def test_proof_ok_survives_text_modification_only_when_proof_changes():
    values, by_num = _nda_values()
    target = next(v for v in values if v.field == "notice_days")
    clause = by_num[target.clause_number]
    modified_outside = clause.text + " Extra text outside the proof span."
    assert proof_ok(target, modified_outside) is True
    modified_inside = (
        clause.text[: target.span_start]
        + "CHANGED"
        + clause.text[target.span_end :]
    )
    assert proof_ok(target, modified_inside) is False
