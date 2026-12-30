"""70/30 split of generated contracts into dev and locked sets.

Handbook Stage 1 closure, issue #20:
- "Use about 70% while you build. Keep about 30% locked away and use it only
  at the end of a stage" (Page 8)
- "If you tune your system on the locked part, your final score means nothing"
  (Page 8)

Reads data/generated/contracts/C*.txt ids, shuffles with SPLIT_SEED,
takes 42 as dev and 18 as locked, writes eval/split.json.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

SPLIT_SEED = 7
REPO_ROOT = Path(__file__).parent.parent
CONTRACTS_DIR = REPO_ROOT / "data" / "generated" / "contracts"
SPLIT_PATH = Path(__file__).parent / "split.json"
DEV_COUNT = 42
LOCKED_COUNT = 18


def build_split() -> dict:
    ids = sorted(p.stem for p in CONTRACTS_DIR.glob("C*.txt"))
    if len(ids) != DEV_COUNT + LOCKED_COUNT:
        raise ValueError(
            f"expected {DEV_COUNT + LOCKED_COUNT} contracts, found {len(ids)}"
        )
    rng = random.Random(SPLIT_SEED)
    shuffled = list(ids)
    rng.shuffle(shuffled)
    dev = sorted(shuffled[:DEV_COUNT])
    locked = sorted(shuffled[DEV_COUNT:])
    split = {"seed": SPLIT_SEED, "dev": dev, "locked": locked}
    SPLIT_PATH.write_text(json.dumps(split, indent=2, sort_keys=True), encoding="utf-8")
    return split


if __name__ == "__main__":
    s = build_split()
    print(f"dev: {len(s['dev'])} contracts")
    print(f"locked: {len(s['locked'])} contracts")
    print(f"wrote {SPLIT_PATH}")
