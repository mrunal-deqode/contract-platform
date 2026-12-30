"""Tests for all 8 contract templates (handbook Stage 1 closure, issue #18)."""

from pathlib import Path

from extract.rules import extract_all
from reader.base import DocumentText, PageText
from reader.clause_splitter import split_clauses
from reader.template_filler import fill_template

TEMPLATES_DIR = Path(__file__).parent.parent / "data" / "templates"


def _fill(template_name: str, values: dict) -> str:
    template = (TEMPLATES_DIR / template_name).read_text(encoding="utf-8")
    return fill_template(template, values)


def _run(text: str):
    d = DocumentText(source="test.txt", pages=[PageText(1, text)])
    clauses = split_clauses(d)
    values = extract_all(clauses)
    return clauses, values


def test_all_eight_templates_exist():
    expected = {
        "supply_agreement.txt",
        "nda.txt",
        "sow.txt",
        "amendment.txt",
        "consulting_agreement.txt",
        "license_agreement.txt",
        "purchase_order.txt",
        "service_level_agreement.txt",
    }
    present = {p.name for p in TEMPLATES_DIR.glob("*.txt")}
    assert expected.issubset(present)


def test_supply_agreement_fills_and_extracts():
    text = _fill(
        "supply_agreement.txt",
        {
            "effective_date": "2026-08-01",
            "supplier": "Acme Corp",
            "buyer": "Beta Ltd",
            "currency": "GBP",
            "amount": "50000",
            "payment_days": "30",
            "term_years": "3",
            "notice_days": "60",
            "liability_months": "12",
            "country": "India",
        },
    )
    assert "{" not in text
    clauses, values = _run(text)
    by_field = {}
    for v in values:
        by_field.setdefault(v.field, []).append(v.value)
    assert by_field.get("amount") == ["50000"]
    assert "term_years" in by_field and "notice_days" in by_field


def test_nda_fills_and_extracts():
    text = _fill(
        "nda.txt",
        {
            "effective_date": "2026-09-15",
            "disclosing_party": "Zenith Corp",
            "receiving_party": "Orbit Ltd",
            "confidential_scope": "any proprietary pricing data",
            "term_years": "5",
            "notice_days": "45",
            "country": "India",
        },
    )
    assert "{" not in text
    clauses, values = _run(text)
    by_field = {}
    for v in values:
        by_field.setdefault(v.field, []).append(v.value)
    assert by_field.get("party_disclosing_party") == ["Zenith Corp"]
    assert by_field.get("party_receiving_party") == ["Orbit Ltd"]
    assert by_field.get("term_years") == ["5"]
    assert by_field.get("notice_days") == ["45"]


def test_sow_fills_and_extracts():
    text = _fill(
        "sow.txt",
        {
            "effective_date": "2026-10-01",
            "supplier": "Delta Services Ltd",
            "buyer": "Omega Corp",
            "deliverable_count": "5",
            "currency": "GBP",
            "amount": "250000",
            "payment_days": "30",
            "service_level": "99.5% uptime",
            "term_years": "2",
            "notice_days": "60",
            "country": "India",
        },
    )
    assert "{" not in text
    clauses, values = _run(text)
    by_field = {}
    for v in values:
        by_field.setdefault(v.field, []).append(v.value)
    assert by_field.get("amount") == ["250000"]
    assert by_field.get("term_years") == ["2"]
    assert "60" in by_field.get("notice_days", [])


def test_amendment_fills_and_extracts():
    text = _fill(
        "amendment.txt",
        {
            "amendment_date": "2026-12-01",
            "party_a": "Acme Corp",
            "party_b": "Beta Ltd",
            "original_contract_title": "Supply Agreement C118",
            "changed_clause": "4",
            "old_value": "thirty (30) days",
            "new_value": "sixty (60) days",
            "country": "India",
        },
    )
    assert "{" not in text
    clauses, values = _run(text)
    notice_values = sorted(v.value for v in values if v.field == "notice_days")
    assert notice_values == ["30", "60"]


def test_consulting_agreement_fills_and_extracts():
    text = _fill(
        "consulting_agreement.txt",
        {
            "effective_date": "2027-01-15",
            "consultant": "TechPro Consulting",
            "client": "Global Corp",
            "currency": "USD",
            "amount": "150000",
            "payment_days": "30",
            "indemnity_cap": "USD 500000",
            "liability_months": "12",
            "term_years": "3",
            "notice_days": "90",
            "country": "New York, USA",
        },
    )
    assert "{" not in text
    clauses, values = _run(text)
    amounts = sorted(v.value for v in values if v.field == "amount")
    assert amounts == ["150000", "500000"]


def test_license_agreement_fills_and_extracts():
    text = _fill(
        "license_agreement.txt",
        {
            "effective_date": "2027-02-01",
            "licensor": "SoftCo Inc",
            "licensee": "DataCorp Ltd",
            "currency": "EUR",
            "amount": "75000",
            "payment_days": "45",
            "data_protection_days": "30",
            "liability_months": "6",
            "term_years": "1",
            "notice_days": "60",
            "country": "Germany",
        },
    )
    assert "{" not in text
    clauses, values = _run(text)
    notice_values = sorted(v.value for v in values if v.field == "notice_days")
    assert notice_values == ["30", "45", "60"]
    assert any(v.field == "amount" and v.value == "75000" for v in values)


def test_purchase_order_fills_and_extracts():
    text = _fill(
        "purchase_order.txt",
        {
            "effective_date": "2027-03-01",
            "supplier": "PartsCo Ltd",
            "buyer": "Assembly Inc",
            "currency": "GBP",
            "amount": "12000",
            "payment_days": "15",
            "renewal_years": "1",
            "term_years": "2",
            "notice_days": "30",
            "service_level": "98% on-time delivery",
            "country": "India",
        },
    )
    assert "{" not in text
    clauses, values = _run(text)
    term_values = sorted(v.value for v in values if v.field == "term_years")
    assert term_values == ["1", "2"]


def test_service_level_agreement_fills_and_extracts():
    text = _fill(
        "service_level_agreement.txt",
        {
            "effective_date": "2027-04-01",
            "provider": "CloudHost Inc",
            "customer": "EnterpriseCo Ltd",
            "uptime_percent": "99.9%",
            "currency": "USD",
            "amount": "200000",
            "payment_days": "30",
            "liability_months": "12",
            "data_protection_days": "45",
            "term_years": "3",
            "notice_days": "60",
            "country": "California, USA",
        },
    )
    assert "{" not in text
    clauses, values = _run(text)
    notice_values = sorted(v.value for v in values if v.field == "notice_days")
    assert notice_values == ["30", "45", "60"]


def test_difficult_cases_fills_and_extracts():
    text = _fill(
        "difficult_cases.txt",
        {
            "effective_date": "2027-05-01",
            "party_a": "RiskyCo Ltd",
            "party_b": "CarefulBuyer Inc",
            "currency": "GBP",
            "amount": "50000",
            "line_item_1": "1000",
            "line_item_2": "500",
            "notice_days": "45",
            "inspection_days": "14",
            "country": "India",
        },
    )
    assert "{" not in text
    clauses, values = _run(text)
    numbers = [c.number for c in clauses]
    assert numbers == ["preamble", "1", "2", "3", "4", "5", "(a)", "(b)", "6"]
    amounts = {v.value for v in values if v.field == "amount"}
    assert amounts == {"1000", "500", "50000"}
    clause2 = next(c for c in clauses if c.number == "2")
    assert "not be liable" in clause2.text
    assert "except to the extent" in clause2.text
