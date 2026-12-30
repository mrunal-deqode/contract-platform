"""Find defined terms such as '"Services" means ...' in contract clauses.

Handbook Stage 1, issue #10:
- Finds '"Term" means ...' patterns -> term, meaning, clause_number (Page 10)
- Handles quoted terms and capitalised defined terms
- Output mirrors definitions table (Page 7): term, meaning, clause_id
  (clause_number for now; DB maps to clause_id in Stage 2)
- Same proof discipline as extracted values (Page 10): proof, span, page

Boundary rule (decided 2026-12-30, option (a)): meaning runs from after
"means"/"shall mean" to the first period followed by whitespace or end of
string, or to the end of the clause if no such period exists.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from reader.clause_splitter import Clause


@dataclass(frozen=True)
class DefinedTerm:
    term: str
    meaning: str
    clause_number: str
    page: int
    proof: str
    span_start: int
    span_end: int


# Quoted term: "Services" means ... / "Services" shall mean ...
# [ \t]+ keeps words on one line (a term never spans a newline).
# (?=\n|$) so multi-line clause text matches per line.
_QUOTED_DEF = re.compile(
    r'"(?P<term>[^"]+)"[ \t]+(?:means|shall[ \t]+mean)[ \t]+(?P<meaning>.+?)(?=\n|$)',
    re.IGNORECASE,
)

# Capitalised term (TWO or more Capitalised words): Confidential Information means ...
# Requiring 2+ words avoids prose false positives like "This means ..."
# (decided 2026-12-30, option (b)).
_CAPITALISED_DEF = re.compile(
    r'(?P<term>[A-Z][a-z]+(?:[ \t]+[A-Z][a-z]+)+)[ \t]+(?:means|shall[ \t]+mean)[ \t]+(?P<meaning>.+?)(?=\n|$)'
)

# Stop meaning at first period followed by whitespace or end-of-string
_PERIOD_BREAK = re.compile(r"\.(?=\s|$)")


def _trim_meaning(meaning: str) -> str:
    m = _PERIOD_BREAK.search(meaning)
    if m:
        return meaning[: m.start() + 1].strip()
    return meaning.strip()


def find_definitions(clauses: list[Clause]) -> list[DefinedTerm]:
    """Find defined terms in all clauses."""
    results: list[DefinedTerm] = []
    for clause in clauses:
        text = clause.text
        for pattern in (_QUOTED_DEF, _CAPITALISED_DEF):
            for m in pattern.finditer(text):
                term = m.group("term").strip()
                raw_meaning = m.group("meaning").strip()
                meaning = _trim_meaning(raw_meaning)
                end = m.start("meaning") + len(meaning)
                results.append(
                    DefinedTerm(
                        term=term,
                        meaning=meaning,
                        clause_number=clause.number,
                        page=clause.page_from,
                        proof=text[m.start():end],
                        span_start=m.start(),
                        span_end=end,
                    )
                )
    return results
