"""Count numbered clauses in a contract text.

First, simplest version of the clause splitter (handbook Stage 1).
Only handles top-level "N." numbering.
"""

import re

_CLAUSE_START = re.compile(r"^\s*(\d+)\.\s+", re.MULTILINE)


def count_clauses(text: str) -> int:
    """Return the number of top-level numbered clauses in ``text``.

    Only lines that start with "<number>. " are counted, so a sentence
    like "See clause 9.2" in the middle of a line is NOT counted
    (handbook Page 11: accept a number only at the start of a line).
    """
    return len(_CLAUSE_START.findall(text))
