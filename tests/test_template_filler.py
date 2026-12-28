"""Tests for reader.template_filler."""

from pathlib import Path

import pytest

from reader.template_filler import MissingTemplateValue, fill_template

TEMPLATE_PATH = Path(__file__).parent.parent / "data" / "templates" / "supply_agreement.txt"


def test_fill_replaces_placeholder():
    assert fill_template("Hello {name}", {"name": "Mrunal"}) == "Hello Mrunal"


def test_missing_value_raises_with_placeholder_name():
    with pytest.raises(MissingTemplateValue) as excinfo:
        fill_template("Hello {name}", {})
    assert "{name}" in str(excinfo.value)


def test_extra_values_are_ignored():
    result = fill_template("Hello {name}", {"name": "Mrunal", "unused": 123})
    assert result == "Hello Mrunal"


def test_fill_real_supply_agreement_template():
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    values = {
        "effective_date": "2026-08-01",
        "supplier": "Acme Corp",
        "buyer": "Beta Ltd",
        "currency": "GBP",
        "amount": "50000",
        "payment_days": "30",
        "term_years": "3",
        "notice_days": "60",
        "liability_months": "12",
        "country": "England and Wales",
    }
    result = fill_template(template, values)
    assert "{" not in result
    assert "Acme Corp" in result
    assert "60" in result
    assert "England and Wales" in result
