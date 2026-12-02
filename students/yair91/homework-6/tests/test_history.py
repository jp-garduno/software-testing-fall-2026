"""Tests for the borrowing history the library keeps."""

from datetime import date


def test_the_history_records_what_a_member_borrowed(library):
    # Arrange
    library.borrow_book("M-001", "1234567890", on_date=date(2026, 1, 1))

    # Act
    entries = library.member_history("M-001")

    # Assert
    assert [(entry["event"], entry["isbn"]) for entry in entries] == [("borrow", "1234567890")]


def test_the_history_records_a_return_with_the_fee_it_charged(library):
    # Arrange
    library.borrow_book("M-001", "1234567890", on_date=date(2026, 1, 1))

    # Act
    library.return_book("M-001", "1234567890", on_date=date(2026, 1, 18))

    # Assert
    assert [(entry["event"], entry["fee"]) for entry in library.member_history("M-001")] == [
        ("borrow", 0.0),
        ("return", 3.0),
    ]
