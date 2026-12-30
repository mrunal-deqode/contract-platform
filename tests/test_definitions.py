"""Tests for extract.definitions (defined term finder)."""

from pathlib import Path

from extract.definitions import DefinedTerm, find_definitions
from reader.clause_splitter import Clause, split_clauses
from reader.text_reader import TextReader

NDA_PATH = Path(__file__).parent.parent / "data" / "nda_sample.txt"


def _clause(text: str, number: str = "1") -> Clause:
    return Clause(number=number, title="", text=text, page_from=1, page_to=1)


def test_nda_finds_confidential_information():
    d = TextReader().read(NDA_PATH)
    clauses = split_clauses(d)
    terms = find_definitions(clauses)
    assert len(terms) == 1
    t = terms[0]
    assert t.term == "Confidential Information"
    assert t.meaning == "any non-public information shared between the parties."
    assert t.clause_number == "1"


def test_quoted_term_definition():
    terms = find_definitions([_clause('"Services" means the consulting work in Schedule A.')])
    assert len(terms) == 1
    assert terms[0].term == "Services"
    assert terms[0].meaning == "the consulting work in Schedule A."


def test_shall_mean_variant():
    terms = find_definitions([_clause('"Effective Date" shall mean 1st August, 2026. Other text here.')])
    assert len(terms) == 1
    assert terms[0].term == "Effective Date"
    assert terms[0].meaning == "1st August, 2026."


def test_capitalised_two_word_term():
    terms = find_definitions([_clause("Payment Terms means the schedule in Exhibit B.")])
    assert len(terms) == 1
    assert terms[0].term == "Payment Terms"
    assert terms[0].meaning == "the schedule in Exhibit B."


def test_single_capitalised_word_unquoted_is_not_a_term():
    terms = find_definitions([_clause("This means the Buyer must pay.")])
    assert terms == []


def test_meaning_stops_at_first_period():
    terms = find_definitions(
        [_clause("Payment Terms means the schedule in Exhibit B. It is binding.")]
    )
    assert len(terms) == 1
    assert terms[0].meaning == "the schedule in Exhibit B."


def test_no_definition_clause_returns_empty():
    terms = find_definitions([_clause("The Receiving Party shall keep all information secret.")])
    assert terms == []


def test_definition_proof_span_matches_clause_text():
    clauses = [
        _clause("Confidential Information means any non-public information shared between the parties."),
        _clause('"Services" means the consulting work in Schedule A.', number="2"),
    ]
    terms = find_definitions(clauses)
    assert len(terms) == 2
    by_clause = {c.number: c for c in clauses}
    for t in terms:
        clause = by_clause[t.clause_number]
        assert clause.text[t.span_start:t.span_end] == t.proof


def test_definition_in_preamble_is_found():
    # Preamble is emitted by split_clauses with number "preamble"
    from reader.base import DocumentText, PageText

    d = DocumentText(
        source="x.txt",
        pages=[
            PageText(
                1,
                'This Agreement is made between Acme Corp and Beta Ltd.\n'
                '"Services" means the consulting work in Schedule A.\n'
                "1. Payment\nPayment Terms means the schedule in Exhibit B.",
            )
        ],
    )
    clauses = split_clauses(d)
    terms = find_definitions(clauses)
    assert any(t.term == "Services" and t.clause_number == "preamble" for t in terms)
    assert any(t.term == "Payment Terms" and t.clause_number == "1" for t in terms)
