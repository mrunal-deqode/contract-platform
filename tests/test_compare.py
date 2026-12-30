"""Tests for versions.compare (version comparison)."""

from reader.clause_splitter import Clause
from versions.compare import ClauseChange, compare_versions, diff_summary


def _clause(number: str, title: str, text: str) -> Clause:
    return Clause(number=number, title=title, text=text, page_from=1, page_to=1)


def test_changed_word_same_number_same_title():
    old = [_clause("1", "Payment", "1. Payment\nThe Buyer shall pay GBP 50,000 within 30 days.")]
    new = [_clause("1", "Payment", "1. Payment\nThe Buyer shall pay GBP 50,000 within 60 days.")]
    changes = compare_versions(old, new, from_version="v1", to_version="v2")
    assert len(changes) == 1
    c = changes[0]
    assert c.kind == "changed"
    assert c.clause_number == "1"
    assert "30 days" in c.old_text
    assert "60 days" in c.new_text
    assert c.from_version == "v1"
    assert c.to_version == "v2"


def test_moved_clause_number_changed_text_same():
    old = [_clause("2", "Termination", "2. Termination\nEither party may end with thirty (30) days notice.")]
    new = [_clause("13", "Termination", "13. Termination\nEither party may end with thirty (30) days notice.")]
    changes = compare_versions(old, new)
    assert len(changes) == 1
    c = changes[0]
    assert c.kind == "moved"
    assert c.clause_number == "13"
    assert c.old_number == "2"


def test_removed_clause():
    old = [_clause("3", "Governing Law", "3. Governing Law\nGoverned by England and Wales.")]
    new = []
    changes = compare_versions(old, new)
    assert len(changes) == 1
    assert changes[0].kind == "removed"
    assert changes[0].clause_number == "3"
    assert changes[0].new_text == ""


def test_added_clause():
    old = []
    new = [_clause("4", "Confidentiality", "4. Confidentiality\nBoth parties keep information secret.")]
    changes = compare_versions(old, new)
    assert len(changes) == 1
    assert changes[0].kind == "added"
    assert changes[0].clause_number == "4"
    assert changes[0].old_text == ""


def test_identical_versions_return_no_changes():
    old = [_clause("1", "Payment", "1. Payment\nThe Buyer shall pay within 30 days.")]
    new = [_clause("1", "Payment", "1. Payment\nThe Buyer shall pay within 30 days.")]
    assert compare_versions(old, new) == []


def test_changed_title_same_number_is_changed():
    old = [_clause("9", "Liability", "9. Liability\nLimit is 12 months of fees.")]
    new = [_clause("9", "Limitation of Liability", "9. Limitation of Liability\nLimit is 12 months of fees.")]
    changes = compare_versions(old, new)
    assert len(changes) == 1
    assert changes[0].kind == "changed"
    assert changes[0].clause_number == "9"


def test_dissimilar_clause_is_not_moved():
    old = [_clause("5", "Insurance", "5. Insurance\nThe Supplier shall maintain public liability insurance of GBP 5,000,000.")]
    new = [_clause("8", "Data Protection", "8. Data Protection\nPersonal data shall be processed under GDPR and deleted within 30 days.")]
    changes = compare_versions(old, new)
    kinds = sorted(c.kind for c in changes)
    assert kinds == ["added", "removed"]


def test_diff_summary_shows_removed_and_added_lines():
    old = "1. Payment\nThe Buyer shall pay within 30 days."
    new = "1. Payment\nThe Buyer shall pay within 60 days."
    summary = diff_summary(old, new)
    assert "-The Buyer shall pay within 30 days." in summary
    assert "+The Buyer shall pay within 60 days." in summary


def test_preamble_handled_like_normal_clause():
    old = [
        _clause("preamble", "", 'This Agreement is made between Acme Corp ("Supplier") and Beta Ltd ("Buyer").'),
        _clause("1", "Payment", "1. Payment\nPay within 30 days."),
    ]
    new = [
        _clause("preamble", "", 'This Agreement is made between Acme Corp ("Supplier") and Gamma Ltd ("Buyer").'),
        _clause("1", "Payment", "1. Payment\nPay within 30 days."),
    ]
    changes = compare_versions(old, new)
    assert len(changes) == 1
    assert changes[0].kind == "changed"
    assert changes[0].clause_number == "preamble"


def test_empty_inputs():
    c = _clause("1", "Payment", "1. Payment\nPay within 30 days.")
    assert compare_versions([], []) == []
    added = compare_versions([], [c])
    assert len(added) == 1 and added[0].kind == "added"
    removed = compare_versions([c], [])
    assert len(removed) == 1 and removed[0].kind == "removed"
