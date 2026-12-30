"""Tests for eval.run_stage1 (Stage 1 evaluation)."""

import json
from pathlib import Path

import pytest

from data.answer_key import build_answer_key
from data.generate import main as generate_main
from eval.run_stage1 import run
from eval.split import build_split


@pytest.fixture(scope="module")
def dev_result():
    generate_main()
    build_answer_key()
    build_split()
    return run("dev")


def test_eval_stage1_result_structure(dev_result):
    assert "meta" in dev_result
    assert "overall" in dev_result
    assert "per_contract" in dev_result
    assert "comparison" in dev_result
    assert dev_result["meta"]["set"] == "dev"
    assert dev_result["meta"]["contracts_evaluated"] == 42


def test_eval_stage1_clause_accuracy_high(dev_result):
    o = dev_result["overall"]
    assert o["clause_count_accuracy"] >= 0.9
    assert o["clause_number_accuracy"] >= 0.9


def test_eval_stage1_field_f1_high(dev_result):
    o = dev_result["overall"]
    assert o["fields"], "expected at least one field evaluated"
    for field, metrics in o["fields"].items():
        assert metrics["f1"] >= 0.8, f"{field} f1 too low: {metrics}"


def test_eval_stage1_proof_validity_high(dev_result):
    o = dev_result["overall"]
    assert o["proof_validity_rate"] >= 0.95


def test_eval_stage1_per_contract_complete(dev_result):
    split = json.loads(
        (Path(__file__).parent.parent / "eval" / "split.json").read_text(encoding="utf-8")
    )
    for cid in split["dev"]:
        assert cid in dev_result["per_contract"], f"missing {cid}"
    assert len(dev_result["per_contract"]) == 42
