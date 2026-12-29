"""Split document text into numbered clauses.

Handbook Stage 1, issue #7: "A clause splitter that understands 1., 1.1,
(a) and titles." Output mirrors the clauses table (handbook Page 7):
number, title, text, page_from, page_to, parent_id.

Design choice (handbook Page 10 Options): number patterns first (regex),
layout/font size only if a test fails. A number counts as a clause start
only at the beginning of a line, so "See clause 9.2" mid-sentence is
never a clause (handbook Page 11).

Lettered clauses (a), (b), (i), (ii) inherit the nearest preceding
numbered clause as parent_id (option (a), decided 2026-12-29).

Preamble: non-empty text before the first clause start is emitted as a
Clause with number="preamble" so extractors see parties, dates and
effective dates that sit before clause 1 (handbook Page 4 example,
step 3: "the rules find the start date, the parties").
"""

from __future__ import annotations

from dataclasses import dataclass
import re

from reader.base import DocumentText

# Top-level: "1." or "1.1" (dotted numbers) at start of line
_NUMBERED = re.compile(r"^\s*(\d+(?:\.\d+)*)\.?\s+(.*)$")
# Lettered: "(a)" or "(i)" at start of line
_LETTERED = re.compile(r"^\s*(\([a-z]+\))\s+(.*)$")


@dataclass(frozen=True)
class Clause:
    number: str
    title: str
    text: str
    page_from: int
    page_to: int
    parent_id: str | None = None


def _is_title(candidate: str) -> bool:
    """A short first line with no terminal punctuation is treated as a title."""
    c = candidate.strip()
    if not c or len(c) > 80:
        return False
    return not c.endswith((".", ";", ":", ","))


def _parent_number(number: str) -> str | None:
    """Parent for a numbered sub-clause: 1.2 -> 1; top-level 1 -> None."""
    if "." in number:
        return number.rsplit(".", 1)[0]
    return None


def split_clauses(document: DocumentText) -> list[Clause]:
    """Split a DocumentText into Clause objects, preserving page numbers."""
    raw: list[tuple[int, str]] = []  # (page_number, line)
    for page in document.pages:
        if not page.readable:
            continue
        for line in page.text.splitlines():
            raw.append((page.page_number, line))

    starts: list[tuple[int, str, str, int, bool]] = []  # (index, number, first_text, page, is_lettered)
    for idx, (page_no, line) in enumerate(raw):
        m = _NUMBERED.match(line)
        if m:
            starts.append((idx, m.group(1), m.group(2), page_no, False))
            continue
        m2 = _LETTERED.match(line)
        if m2:
            starts.append((idx, m2.group(1), m2.group(2), page_no, True))

    clauses: list[Clause] = []

    # Preamble: non-empty text before the first clause start
    first_start = starts[0][0] if starts else len(raw)
    preamble_lines = [raw[i][1] for i in range(0, first_start)]
    preamble_text = "\n".join(preamble_lines).strip()
    if preamble_text:
        preamble_page_from = raw[0][0]
        preamble_page_to = raw[first_start - 1][0] if first_start > 0 else raw[0][0]
        clauses.append(
            Clause(
                number="preamble",
                title="",
                text=preamble_text,
                page_from=preamble_page_from,
                page_to=preamble_page_to,
                parent_id=None,
            )
        )

    last_numbered: str | None = None
    for s_idx, (start_idx, number, first_text, start_page, is_lettered) in enumerate(starts):
        end_idx = starts[s_idx + 1][0] if s_idx + 1 < len(starts) else len(raw)
        body_lines = [raw[i][1] for i in range(start_idx + 1, end_idx)]
        end_page = raw[end_idx - 1][0]
        if is_lettered:
            parent = last_numbered
        else:
            parent = _parent_number(number)
            last_numbered = number
        if _is_title(first_text):
            title = first_text.strip()
        else:
            title = ""
        body_lines = [first_text] + body_lines
        clauses.append(
            Clause(
                number=number,
                title=title,
                text="\n".join(body_lines).strip(),
                page_from=start_page,
                page_to=end_page,
                parent_id=parent,
            )
        )
    return clauses
