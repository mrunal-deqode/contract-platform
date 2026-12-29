"""Tests for reader.clause_splitter."""

from pathlib import Path

from reader.base import DocumentText, PageText
from reader.clause_splitter import split_clauses
from reader.text_reader import TextReader

NDA_PATH = Path(__file__).parent.parent / "data" / "nda_sample.txt"


def test_nda_splits_into_six_clauses():
    d = TextReader().read(NDA_PATH)
    clauses = split_clauses(d)
    assert len(clauses) == 7
    assert [c.number for c in clauses] == ["preamble", "1", "2", "3", "4", "5", "6"]
    assert all(c.page_from == 1 and c.page_to == 1 for c in clauses)
    assert clauses[0].number == "preamble"
    assert "Acme Corp" in clauses[0].text
    assert clauses[1].text.startswith("Confidential Information means")


def test_false_start_mid_sentence_is_not_a_clause():
    d = DocumentText(
        source="x.txt",
        pages=[PageText(1, "1. First clause.\nSee clause 9.2 for details.\n2. Second clause.")],
    )
    clauses = split_clauses(d)
    assert len(clauses) == 2
    assert clauses[0].number == "1"
    assert "See clause 9.2" in clauses[0].text
    assert clauses[1].number == "2"


def test_sublevel_and_lettered_parents():
    d = DocumentText(
        source="x.txt",
        pages=[
            PageText(
                1,
                "1. Termination\n"
                "1.1 Either party may end this Agreement.\n"
                "(a) with notice.\n"
                "(b) without notice.\n"
                "2. Payment\n"
                "2.1 The Buyer shall pay.",
            )
        ],
    )
    clauses = split_clauses(d)
    by_num = {c.number: c for c in clauses}
    assert by_num["1"].parent_id is None
    assert by_num["1.1"].parent_id == "1"
    assert by_num["(a)"].parent_id == "1.1"
    assert by_num["(b)"].parent_id == "1.1"
    assert by_num["2"].parent_id is None
    assert by_num["2.1"].parent_id == "2"


def test_titles_are_detected():
    d = DocumentText(
        source="x.txt",
        pages=[
            PageText(
                1,
                "1. Termination\n"
                "This clause explains termination.\n"
                "2. Payment\n"
                "2.1 The Buyer shall pay within 30 days.",
            )
        ],
    )
    clauses = split_clauses(d)
    by_num = {c.number: c for c in clauses}
    assert by_num["1"].title == "Termination"
    assert by_num["2"].title == "Payment"
    assert by_num["2.1"].title == ""


def test_clause_spanning_two_pages():
    d = DocumentText(
        source="x.txt",
        pages=[
            PageText(1, "1. Termination\nThis clause starts on page one."),
            PageText(2, "It continues on page two.\n2. Payment\n2.1 Pay within 30 days."),
        ],
    )
    clauses = split_clauses(d)
    by_num = {c.number: c for c in clauses}
    assert by_num["1"].page_from == 1
    assert by_num["1"].page_to == 2
    assert by_num["2"].page_from == 2
    assert by_num["2"].page_to == 2


def test_empty_document_returns_empty_list():
    d = DocumentText(source="x.txt", pages=[PageText(1, "")])
    assert split_clauses(d) == []


def test_unreadable_pages_are_skipped():
    d = DocumentText(
        source="x.txt",
        pages=[
            PageText(1, "1. First clause.", readable=True),
            PageText(2, "", readable=False),
            PageText(3, "2. Second clause.", readable=True),
        ],
    )
    clauses = split_clauses(d)
    assert [c.number for c in clauses] == ["1", "2"]
    assert clauses[1].page_from == 3


def test_multi_line_clause_text():
    d = DocumentText(
        source="x.txt",
        pages=[
            PageText(
                1,
                "1. Confidentiality\n"
                "The Receiving Party shall keep all\n"
                "Confidential Information secret.",
            )
        ],
    )
    clauses = split_clauses(d)
    assert len(clauses) == 1
    assert clauses[0].title == "Confidentiality"
    assert "The Receiving Party shall keep all" in clauses[0].text
    assert "Confidential Information secret." in clauses[0].text


def test_parent_is_none_when_no_preceding_number():
    d = DocumentText(
        source="x.txt",
        pages=[PageText(1, "(a) standalone lettered clause.")],
    )
    clauses = split_clauses(d)
    assert len(clauses) == 1
    assert clauses[0].number == "(a)"
    assert clauses[0].parent_id is None


def test_page_numbers_are_one_based_and_ordered():
    d = DocumentText(
        source="x.txt",
        pages=[
            PageText(1, "1. First\n1.1 Sub"),
            PageText(2, "2. Second"),
            PageText(3, "3. Third"),
        ],
    )
    clauses = split_clauses(d)
    assert [c.number for c in clauses] == ["1", "1.1", "2", "3"]
    assert [c.page_from for c in clauses] == [1, 1, 2, 3]
