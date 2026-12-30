"""Tests for eval.split."""

from data.answer_key import build_answer_key
from data.generate import main as generate_main
from eval.split import SPLIT_PATH, build_split


def _setup():
    generate_main()
    build_answer_key()
    return build_split()


def test_split_counts():
    s = _setup()
    assert len(s["dev"]) == 42
    assert len(s["locked"]) == 18
    assert len(s["dev"]) + len(s["locked"]) == 60


def test_no_overlap():
    s = _setup()
    assert set(s["dev"]).isdisjoint(set(s["locked"]))


def test_all_ids_exist_in_answer_key():
    s = _setup()
    key = build_answer_key()
    assert set(s["dev"]).issubset(key.keys())
    assert set(s["locked"]).issubset(key.keys())


def test_split_is_deterministic():
    a = _setup()
    b = _setup()
    assert a == b


def test_split_file_is_written():
    _setup()
    assert SPLIT_PATH.exists()
