"""Print 10 contracts with their answer-key entries for manual verification.

Handbook Stage 1 closure, issue #20:
- "Check 10 contracts by hand, because a mistake in the script would make
  the whole answer key wrong" (Page 7)

Selects 10 contracts spanning the templates (at least 1 per template),
prints the answer key entry and the contract text. A human reads and
confirms that the truth is actually in the contract.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent
CONTRACTS_DIR = REPO_ROOT / "data" / "generated" / "contracts"
ANSWER_KEY_PATH = REPO_ROOT / "data" / "generated" / "answer_key.json"


def _pick_ten(answer_key: dict) -> list[str]:
    """Pick one contract per template, plus extras to reach 10."""
    by_template: dict[str, list[str]] = {}
    for cid, entry in sorted(answer_key.items()):
        by_template.setdefault(entry["template"], []).append(cid)
    chosen: list[str] = []
    # one per template
    for template, ids in sorted(by_template.items()):
        chosen.append(ids[0])
    # fill remaining slots with extras from the first templates
    extras: list[str] = []
    for template, ids in sorted(by_template.items()):
        extras.extend(ids[1:])
    while len(chosen) < 10 and extras:
        chosen.append(extras.pop(0))
    return chosen[:10]


def main() -> None:
    answer_key = json.loads(ANSWER_KEY_PATH.read_text(encoding="utf-8"))
    picked = _pick_ten(answer_key)
    for cid in picked:
        entry = answer_key[cid]
        print("=" * 70)
        print(f"CONTRACT {cid}  template={entry['template']}")
        print(f"clause numbers: {entry['expected_clause_numbers']}")
        print(f"clause count:   {entry['expected_clause_count']}")
        print("values (truth from generator):")
        for k, v in sorted(entry["values"].items()):
            print(f"  {k} = {v}")
        print("-" * 70)
        text = (CONTRACTS_DIR / f"{cid}.txt").read_text(encoding="utf-8")
        print(text)
    print("=" * 70)
    print(f"Checked {len(picked)} contracts: {picked}")


if __name__ == "__main__":
    main()
