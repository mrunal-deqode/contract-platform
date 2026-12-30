"""Stage 1 evaluation: run the pipeline on dev or locked and compare to answer key.

Handbook Stage 1 closure, issue #21:
- "eval/results/ - The numbers from every evaluation run, with date and
  settings" (Page 6)
- "Use about 70% while you build. Keep about 30% locked away and use it
  only at the end of a stage" (Page 8)
- Stage 1 done when: correct clause count and pages; every value has proof;
  comparison finds changed word, moved clause, removed clause (Page 11)

CLI:
  uv run python -m eval.run_stage1 --set dev      (default, safe)
  uv run python -m eval.run_stage1 --set locked   (end-of-stage run only)

Writes eval/results/stage1-{timestamp}-{set}.json and prints a summary.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from extract.proof import proof_ok
from extract.rules import ExtractedValue, extract_all
from reader.base import DocumentText, PageText
from reader.clause_splitter import split_clauses
from reader.text_reader import TextReader
from versions.compare import compare_versions

REPO_ROOT = Path(__file__).parent.parent
CONTRACTS_DIR = REPO_ROOT / "data" / "generated" / "contracts"
ANSWER_KEY_PATH = REPO_ROOT / "data" / "generated" / "answer_key.json"
SPLIT_PATH = Path(__file__).parent / "split.json"
RESULTS_DIR = Path(__file__).parent / "results"

# Answer-key field -> extractor field family
FIELD_MAP: dict[str, str] = {
    "notice_days": "notice_days",
    "payment_days": "notice_days",
    "data_protection_days": "notice_days",
    "inspection_days": "notice_days",
    "downtime_days": "notice_days",
    "term_years": "term_years",
    "renewal_years": "term_years",
    "amount": "amount",
    "indemnity_cap": "amount",
    "line_item_1": "amount",
    "line_item_2": "amount",
    "effective_date": "date",
    "amendment_date": "date",
}

PARTY_KEYS = {
    "supplier", "buyer", "consultant", "client", "licensor", "licensee",
    "provider", "customer", "disclosing_party", "receiving_party",
    "party_a", "party_b",
}

NOT_EXTRACTED = {
    "country", "service_level", "uptime_percent", "confidential_scope",
    "deliverable_count", "liability_months",
}


def _map_expected(values: dict[str, str]) -> dict[str, set[str]]:
    """Map answer-key values to extractor field families."""
    expected: dict[str, set[str]] = {}
    for key, value in values.items():
        if key in NOT_EXTRACTED:
            continue
        if key in PARTY_KEYS:
            expected.setdefault("party", set()).add(value)
        elif key in FIELD_MAP:
            expected.setdefault(FIELD_MAP[key], set()).add(value)
    return expected


def _extracted_sets(values: list[ExtractedValue]) -> dict[str, set[str]]:
    extracted: dict[str, set[str]] = {}
    for v in values:
        field = "party" if v.field.startswith("party_") else v.field
        extracted.setdefault(field, set()).add(v.value)
    return extracted


def _prf(expected: set[str], extracted: set[str]) -> tuple[float, float, float]:
    tp = len(expected & extracted)
    precision = tp / len(extracted) if extracted else 0.0
    recall = tp / len(expected) if expected else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    return precision, recall, f1


def evaluate_contract(contract_id: str, entry: dict) -> dict:
    text = (CONTRACTS_DIR / f"{contract_id}.txt").read_text(encoding="utf-8")
    d = DocumentText(source=f"{contract_id}.txt", pages=[PageText(1, text)])
    clauses = split_clauses(d)
    by_number = {c.number: c for c in clauses}

    numbers = [c.number for c in clauses]
    count_ok = len(clauses) == entry["expected_clause_count"]
    numbers_ok = numbers == entry["expected_clause_numbers"]

    extracted_values = extract_all(clauses)
    expected = _map_expected(entry["values"])
    extracted = _extracted_sets(extracted_values)

    proof_ok_count = sum(
        1 for v in extracted_values if proof_ok(v, by_number[v.clause_number].text)
    )
    proof_rate = (
        proof_ok_count / len(extracted_values) if extracted_values else 1.0
    )

    fields = set(expected) | set(extracted)
    per_field = {}
    for f in sorted(fields):
        p, r, f1 = _prf(expected.get(f, set()), extracted.get(f, set()))
        per_field[f] = {"precision": p, "recall": r, "f1": f1}

    return {
        "clause_count_ok": count_ok,
        "clause_numbers_ok": numbers_ok,
        "proof_validity_rate": proof_rate,
        "per_field": per_field,
    }


def evaluate_comparison(amendment_id: str, contract_id: str) -> dict:
    original_path = CONTRACTS_DIR / f"{contract_id}.txt"
    amended_path = REPO_ROOT / "data" / "generated" / "amended_contracts"
    candidates = list(amended_path.glob(f"{contract_id}_amended_{amendment_id}.txt"))
    if not candidates:
        return {"changed_detected": False}
    original_text = original_path.read_text(encoding="utf-8")
    amended_text = candidates[0].read_text(encoding="utf-8")
    old_clauses = split_clauses(
        DocumentText(source=contract_id, pages=[PageText(1, original_text)])
    )
    new_clauses = split_clauses(
        DocumentText(source=candidates[0].name, pages=[PageText(1, amended_text)])
    )
    changes = compare_versions(old_clauses, new_clauses)
    return {"changed_detected": any(c.kind == "changed" for c in changes)}


def run(set_name: str) -> dict:
    split = json.loads(SPLIT_PATH.read_text(encoding="utf-8"))
    answer_key = json.loads(ANSWER_KEY_PATH.read_text(encoding="utf-8"))
    ids = split["dev"] if set_name == "dev" else split["locked"]

    per_contract: dict[str, dict] = {}
    count_ok_total = 0
    numbers_ok_total = 0
    proof_rates: list[float] = []
    field_aggregates: dict[str, dict[str, list[float]]] = {}

    for cid in ids:
        entry = answer_key[cid]
        result = evaluate_contract(cid, entry)
        per_contract[cid] = result
        if result["clause_count_ok"]:
            count_ok_total += 1
        if result["clause_numbers_ok"]:
            numbers_ok_total += 1
        proof_rates.append(result["proof_validity_rate"])
        for field, metrics in result["per_field"].items():
            agg = field_aggregates.setdefault(
                field, {"precision": [], "recall": [], "f1": []}
            )
            for k, v in metrics.items():
                agg[k].append(v)

    overall_fields = {}
    for field, agg in field_aggregates.items():
        overall_fields[field] = {
            k: (sum(vals) / len(vals)) if vals else 0.0
            for k, vals in agg.items()
        }

    comparison_results = {}
    amendments_dir = REPO_ROOT / "data" / "generated" / "amendments"
    for amd_path in sorted(amendments_dir.glob("A*.txt")):
        amendment_id = amd_path.stem
        # find which contract this amendment belongs to by reading its text
        amendment_text = amd_path.read_text(encoding="utf-8")
        # amendment references original contract title via template line: "to the contract titled <Cxxx>"
        import re
        m = re.search(r"to the contract titled (C\d+)", amendment_text)
        if not m:
            continue
        contract_id = m.group(1)
        if contract_id not in ids:
            continue
        comparison_results[amendment_id] = evaluate_comparison(amendment_id, contract_id)

    changed_detected = sum(
        1 for r in comparison_results.values() if r["changed_detected"]
    )
    comparison_rate = (
        changed_detected / len(comparison_results) if comparison_results else 0.0
    )

    result = {
        "meta": {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "set": set_name,
            "contracts_evaluated": len(ids),
            "seed": split["seed"],
        },
        "overall": {
            "clause_count_accuracy": count_ok_total / len(ids) if ids else 0.0,
            "clause_number_accuracy": numbers_ok_total / len(ids) if ids else 0.0,
            "proof_validity_rate": (sum(proof_rates) / len(proof_rates)) if proof_rates else 0.0,
            "comparison_changed_rate": comparison_rate,
            "fields": overall_fields,
        },
        "per_contract": per_contract,
        "comparison": comparison_results,
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_path = RESULTS_DIR / f"stage1-{ts}-{set_name}.json"
    out_path.write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", dest="set_name", choices=["dev", "locked"], default="dev")
    args = parser.parse_args()
    result = run(args.set_name)
    o = result["overall"]
    print(f"Set: {args.set_name} ({result['meta']['contracts_evaluated']} contracts)")
    print(f"Clause count accuracy: {o['clause_count_accuracy']:.2%}")
    print(f"Clause number accuracy: {o['clause_number_accuracy']:.2%}")
    print(f"Proof validity rate: {o['proof_validity_rate']:.2%}")
    print(f"Comparison changed rate: {o['comparison_changed_rate']:.2%}")
    print("Per-field (avg across contracts):")
    for field, m in sorted(o["fields"].items()):
        print(
            f"  {field:12s} precision={m['precision']:.2f} recall={m['recall']:.2f} f1={m['f1']:.2f}"
        )


if __name__ == "__main__":
    main()
