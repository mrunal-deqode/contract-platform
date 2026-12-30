"""Build the answer key from generator values and template clause structures.

Handbook Stage 1 closure, issue #20:
- "You create the contracts from templates, so your script can save the true
  values at the same time" (Page 7)
- "For each contract, save every field with its exact text and page, every
  clause type, all changes between versions, and all flags that should
  appear" (Page 7)

For Stage 1 evaluation we save per contract:
- template name
- values dict (field -> value) as filled by the generator
- expected clause numbers + count (from the template structure)
- expected date (if present in values) and expected amount (if present)

The truth is non-circular: values come from the generator (not the extractor),
and clause structure comes from the template (not the splitter).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

OUT_DIR = Path(__file__).parent / "generated"
TEMPLATES_DIR = Path(__file__).parent / "templates"
VALUES_PATH = OUT_DIR / "values.json"
ANSWER_KEY_PATH = OUT_DIR / "answer_key.json"

_NUMBERED = re.compile(r"^\s*(\d+(?:\.\d+)*)\.?\s+", re.MULTILINE)
_LETTERED = re.compile(r"^\s*(\([a-z]+\))\s+", re.MULTILINE)


def _template_clause_numbers(template_name: str) -> list[str]:
    """Parse a template to get clause numbers in document order + preamble flag."""
    text = (TEMPLATES_DIR / template_name).read_text(encoding="utf-8")
    matches: list[tuple[int, str]] = []
    for m in _NUMBERED.finditer(text):
        matches.append((m.start(), m.group(1)))
    for m in _LETTERED.finditer(text):
        matches.append((m.start(), m.group(1)))
    matches.sort(key=lambda t: t[0])
    numbers: list[str] = []
    first_start = matches[0][0] if matches else len(text)
    if text[:first_start].strip():
        numbers.append("preamble")
    numbers.extend(num for _, num in matches)
    return numbers


_PLACEHOLDER = re.compile(r"\{([a-z_][a-z0-9_]*)\}")


def _template_placeholders(template_name: str) -> set[str]:
    """Return the set of {placeholder} names actually present in the template."""
    text = (TEMPLATES_DIR / template_name).read_text(encoding="utf-8")
    return set(_PLACEHOLDER.findall(text))


def build_answer_key() -> dict:
    values = json.loads(VALUES_PATH.read_text(encoding="utf-8"))
    key: dict = {}
    structure_cache: dict[str, list[str]] = {}
    for contract_id, meta in sorted(values.items()):
        template_name = meta["template"]
        if template_name not in structure_cache:
            structure_cache[template_name] = _template_clause_numbers(template_name)
        clause_numbers = structure_cache[template_name]
        placeholders = _template_placeholders(template_name)
        filtered_values = {
            k: v for k, v in meta["values"].items() if k in placeholders
        }
        key[contract_id] = {
            "template": template_name,
            "values": filtered_values,
            "expected_clause_numbers": clause_numbers,
            "expected_clause_count": len(clause_numbers),
        }
    ANSWER_KEY_PATH.write_text(
        json.dumps(key, indent=2, sort_keys=True), encoding="utf-8"
    )
    return key


if __name__ == "__main__":
    k = build_answer_key()
    print(f"wrote {ANSWER_KEY_PATH} with {len(k)} contracts")
