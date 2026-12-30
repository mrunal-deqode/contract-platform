"""Rule-based extraction for dates, amounts, periods and parties.

Handbook Stage 1, issue #8:
- Rule-based extraction for dates, amounts, periods and parties (Page 10)
- Proof: every value keeps clause, page, and start and end position (Page 10)
- Normalise values but keep the original: value 2026-08-01, text
  "1st August, 2026" (Page 10)
- Split into clauses first, then extract inside each clause (Page 10)

Design: one file with four small regex extractors and an orchestrator
extract_all(). Output shape mirrors the extracted_values table
(handbook Page 7): field, value, clause_number, page, span_start,
span_end, method, plus proof and original_text.

Amounts require a currency marker (ISO code or symbol), so bare numbers
inside "(30) days" or "(3) years" are never treated as amounts.

Ambiguous cases are skipped, never guessed:
- word vs digit mismatch "thirty (60) days" -> skip (future flag)
- ambiguous date 03/04/2026 -> skip (needs country context)
- "not found" is a normal result (handbook Page 10)
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from reader.clause_splitter import Clause


@dataclass(frozen=True)
class ExtractedValue:
    field: str
    value: str
    original_text: str
    proof: str
    clause_number: str
    page: int
    span_start: int
    span_end: int
    method: str = "rule"


_WORD_NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "ninety": 90, "hundred": 100,
}

_MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4,
    "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11, "december": 12,
}

# "thirty (30) days" or "30 days" or "60 days"
_PERIOD_RE = re.compile(
    r"(?:(?P<word>[a-z]+)\s+)?\((?P<digits>\d+)\)\s+(?P<unit>days?|years?)"
    r"|(?P<plain_digits>\d+)\s+(?P<plain_unit>days?|years?)",
    re.IGNORECASE,
)

# Currency amount: ISO code or symbol required, then number.
# \b[A-Z]{3} has left boundary only so GBP250000 (no space) still matches;
# the right side may be a digit or whitespace.
_AMOUNT_RE = re.compile(
    r"(?:(?P<currency_code>\b[A-Z]{3})|(?P<currency_symbol>[£$€]))\s*"
    r"(?P<number>\d[\d,]*(?:\.\d+)?)"
)

# Day Month Year: "1st August, 2026" or "1 August 2026"
_DATE_DMY_RE = re.compile(
    r"(?P<day>\d{1,2})(?:st|nd|rd|th)?\s+"
    r"(?P<month>[A-Za-z]+)\s*,?\s+"
    r"(?P<year>\d{4})"
)

# ISO date: 2026-08-01
_DATE_ISO_RE = re.compile(r"(?P<iso>\d{4}-\d{2}-\d{2})")

# Party pattern: between X ("Role") and Y ("Role")
_PARTY_RE = re.compile(
    r'between\s+(?P<first>.+?)\s+\("(?P<first_role>[^"]+)"\)'
    r'\s+and\s+(?P<second>.+?)\s+\("(?P<second_role>[^"]+)"\)'
)


def _extract_periods(clause: Clause) -> list[ExtractedValue]:
    results: list[ExtractedValue] = []
    for m in _PERIOD_RE.finditer(clause.text):
        digits = m.group("digits") or m.group("plain_digits")
        unit = (m.group("unit") or m.group("plain_unit") or "").lower()
        word = m.group("word")
        if word and digits and word.lower() in _WORD_NUMBERS:
            if _WORD_NUMBERS[word.lower()] != int(digits):
                # "thirty (60) days": word disagrees with digit -> skip, never guess
                continue
        number = int(digits) if digits else (_WORD_NUMBERS.get((word or "").lower(), 0))
        if not number:
            continue
        field = "notice_days" if unit.startswith("day") else "term_years"
        results.append(
            ExtractedValue(
                field=field,
                value=str(number),
                original_text=m.group(0).strip(),
                proof=m.group(0).strip(),
                clause_number=clause.number,
                page=clause.page_from,
                span_start=m.start(),
                span_end=m.end(),
            )
        )
    return results


def _extract_amounts(clause: Clause) -> list[ExtractedValue]:
    results: list[ExtractedValue] = []
    for m in _AMOUNT_RE.finditer(clause.text):
        number_text = m.group("number")
        normalised = number_text.replace(",", "")
        results.append(
            ExtractedValue(
                field="amount",
                value=normalised,
                original_text=m.group(0).strip(),
                proof=m.group(0).strip(),
                clause_number=clause.number,
                page=clause.page_from,
                span_start=m.start(),
                span_end=m.end(),
            )
        )
    return results


def _extract_dates(clause: Clause) -> list[ExtractedValue]:
    results: list[ExtractedValue] = []
    for m in _DATE_ISO_RE.finditer(clause.text):
        results.append(
            ExtractedValue(
                field="date",
                value=m.group("iso"),
                original_text=m.group(0).strip(),
                proof=m.group(0).strip(),
                clause_number=clause.number,
                page=clause.page_from,
                span_start=m.start(),
                span_end=m.end(),
            )
        )
    for m in _DATE_DMY_RE.finditer(clause.text):
        month = m.group("month").lower()
        if month not in _MONTHS:
            continue
        iso = f"{int(m.group('year')):04d}-{_MONTHS[month]:02d}-{int(m.group('day')):02d}"
        results.append(
            ExtractedValue(
                field="date",
                value=iso,
                original_text=m.group(0).strip(),
                proof=m.group(0).strip(),
                clause_number=clause.number,
                page=clause.page_from,
                span_start=m.start(),
                span_end=m.end(),
            )
        )
    return results


def _extract_parties(clause: Clause) -> list[ExtractedValue]:
    results: list[ExtractedValue] = []
    for m in _PARTY_RE.finditer(clause.text):
        for name, role in (
            (m.group("first"), m.group("first_role")),
            (m.group("second"), m.group("second_role")),
        ):
            results.append(
                ExtractedValue(
                    field=f"party_{role.lower().replace(' ', '_')}",
                    value=name.strip(),
                    original_text=m.group(0).strip(),
                    proof=m.group(0).strip(),
                    clause_number=clause.number,
                    page=clause.page_from,
                    span_start=m.start(),
                    span_end=m.end(),
                )
            )
    return results


def extract_all(clauses: list[Clause]) -> list[ExtractedValue]:
    """Run all four rule extractors on every clause."""
    results: list[ExtractedValue] = []
    for clause in clauses:
        results.extend(_extract_periods(clause))
        results.extend(_extract_amounts(clause))
        results.extend(_extract_dates(clause))
        results.extend(_extract_parties(clause))
    return results
