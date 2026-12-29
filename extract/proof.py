"""Proof check: every extracted value must exist in the source clause text.

Handbook Stage 1, issue #9:
- proof_ok(item, text) returns True only if text[span_start:span_end] == proof
  and the value is consistent with the proof (handbook Page 10)
- An invented value returns False
- Removing the proof text makes the check fail (handbook Page 11 "Done when")
- Applied to all extracted values before they are saved
- Same check will gate model-extracted values in Stage 4 (handbook Page 10)

Proof shows that the text exists. It does not show that the meaning is
right, so a person still reads the important clauses (handbook Page 10).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from extract.rules import ExtractedValue

_DATE_DMY_RE = re.compile(
    r"(?P<day>\d{1,2})(?:st|nd|rd|th)?\s+"
    r"(?P<month>[A-Za-z]+)\s*,?\s+"
    r"(?P<year>\d{4})"
)
_DATE_ISO_RE = re.compile(r"(?P<iso>\d{4}-\d{2}-\d{2})")
_MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4,
    "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11, "december": 12,
}


def _date_value_in_proof(value: str, proof: str) -> bool:
    """Check a normalised ISO date is consistent with the proof text."""
    m = _DATE_ISO_RE.search(proof)
    if m:
        return m.group("iso") == value
    m = _DATE_DMY_RE.search(proof)
    if m:
        month = m.group("month").lower()
        if month not in _MONTHS:
            return False
        iso = f"{int(m.group('year')):04d}-{_MONTHS[month]:02d}-{int(m.group('day')):02d}"
        return iso == value
    return False


def _value_consistent_with_proof(item: ExtractedValue) -> bool:
    """Field-aware check that the normalised value is consistent with the proof."""
    if item.field == "amount":
        return item.value in item.proof.replace(",", "")
    if item.field == "date":
        return _date_value_in_proof(item.value, item.proof)
    return item.value in item.proof


def proof_ok(item: ExtractedValue, text: str) -> bool:
    """Return True only if the proof really exists at the claimed span and
    the value is consistent with the proof text."""
    if item.span_start < 0 or item.span_end > len(text):
        return False
    if text[item.span_start:item.span_end] != item.proof:
        return False
    if not item.proof:
        return False
    return _value_consistent_with_proof(item)


def filter_valid(
    values: list[ExtractedValue],
    clauses_by_number: dict[str, object],
) -> tuple[list[ExtractedValue], list[ExtractedValue]]:
    """Split values into (valid, rejected) using proof_ok against clause text."""
    valid: list[ExtractedValue] = []
    rejected: list[ExtractedValue] = []
    for item in values:
        clause = clauses_by_number.get(item.clause_number)
        text = getattr(clause, "text", "")
        if proof_ok(item, text):
            valid.append(item)
        else:
            rejected.append(item)
    return valid, rejected
