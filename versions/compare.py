"""Compare two versions of a contract and report clause changes.

Handbook Stage 1, issue #11:
- "A version comparison that finds added, removed and changed clauses" (Page 10)
- "Compare versions by clause number and title first, then by text. A clause
  can move and get a new number." (Page 10 step 5)
- "The comparison finds a changed word, a moved clause and a removed clause"
  (Page 11 "Done when")
- difflib for exact changes; embeddings come later and only match clauses,
  never prove a change (Page 11 Options)

Output mirrors clause_changes table (Page 7): clause_number, from_version,
to_version, kind, old_text, new_text. We add optional old_number for moved
clauses (decided 2026-12-30).

Similarity threshold for moved clauses: 0.85 (SequenceMatcher.ratio()).
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass

from reader.clause_splitter import Clause

MOVE_SIMILARITY_THRESHOLD = 0.85


@dataclass(frozen=True)
class ClauseChange:
    clause_number: str
    kind: str  # "added" | "removed" | "changed" | "moved"
    old_text: str
    new_text: str
    from_version: str = ""
    to_version: str = ""
    old_number: str | None = None


def diff_summary(old: str, new: str) -> str:
    """Return a readable unified diff of two clause texts."""
    return "\n".join(
        difflib.unified_diff(
            old.splitlines(),
            new.splitlines(),
            fromfile="old",
            tofile="new",
            lineterm="",
        )
    )


def _similarity(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a, b).ratio()


def compare_versions(
    old_clauses: list[Clause],
    new_clauses: list[Clause],
    *,
    from_version: str = "",
    to_version: str = "",
) -> list[ClauseChange]:
    """Compare two lists of clauses and return the changes."""
    old_remaining = list(old_clauses)
    new_remaining = list(new_clauses)
    changes: list[ClauseChange] = []

    def _emit(kind, old_c, new_c, old_number=None):
        changes.append(
            ClauseChange(
                clause_number=(new_c.number if new_c else old_c.number),
                kind=kind,
                old_text=(old_c.text if old_c else ""),
                new_text=(new_c.text if new_c else ""),
                from_version=from_version,
                to_version=to_version,
                old_number=old_number,
            )
        )

    # Pass 1: exact (number, title) match
    matched_new_ids: set[int] = set()
    next_old: list[Clause] = []
    for oc in old_remaining:
        found = None
        for i, nc in enumerate(new_remaining):
            if i in matched_new_ids:
                continue
            if nc.number == oc.number and nc.title == oc.title:
                found = (i, nc)
                break
        if found is None:
            next_old.append(oc)
            continue
        i, nc = found
        matched_new_ids.add(i)
        if oc.text != nc.text:
            _emit("changed", oc, nc)
    old_remaining = next_old

    # Pass 2: number-only match (title differs -> changed)
    next_old = []
    for oc in old_remaining:
        found = None
        for i, nc in enumerate(new_remaining):
            if i in matched_new_ids:
                continue
            if nc.number == oc.number:
                found = (i, nc)
                break
        if found is None:
            next_old.append(oc)
            continue
        i, nc = found
        matched_new_ids.add(i)
        if oc.text != nc.text or oc.title != nc.title:
            _emit("changed", oc, nc)
    old_remaining = next_old

    # Pass 3: similarity match (moved clause: number changed, text similar)
    next_old = []
    for oc in old_remaining:
        best = None
        for i, nc in enumerate(new_remaining):
            if i in matched_new_ids:
                continue
            ratio = _similarity(oc.text, nc.text)
            if ratio >= MOVE_SIMILARITY_THRESHOLD:
                if best is None or ratio > best[0]:
                    best = (ratio, i, nc)
        if best is None:
            next_old.append(oc)
            continue
        _, i, nc = best
        matched_new_ids.add(i)
        _emit("moved", oc, nc, old_number=oc.number)
    old_remaining = next_old

    # Pass 4: leftovers
    for oc in old_remaining:
        _emit("removed", oc, None)
    for i, nc in enumerate(new_remaining):
        if i not in matched_new_ids:
            _emit("added", None, nc)

    return changes
