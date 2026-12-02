"""Tests for the borrowing history the library keeps."""

from datetime import date

from src.book import Book
from src.member import Member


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


def test_the_history_of_one_member_leaves_out_the_loans_of_another(library):
    # Arrange
    library.register_member(Member("M-002", "Ana Lopez"))
    library.borrow_book("M-001", "1234567890", on_date=date(2026, 1, 1))
    library.borrow_book("M-002", "1234567890", on_date=date(2026, 1, 2))

    # Act
    entries = library.member_history("M-002")

    # Assert
    assert [entry["member_id"] for entry in entries] == ["M-002"]


def test_the_most_borrowed_book_is_the_one_taken_out_most_often(library):
    # Arrange
    library.add_book(Book("1234567891", "Refactoring", "Martin Fowler", copies=1))
    library.borrow_book("M-001", "1234567890", on_date=date(2026, 1, 1))
    library.return_book("M-001", "1234567890", on_date=date(2026, 1, 2))
    library.borrow_book("M-001", "1234567890", on_date=date(2026, 1, 3))
    library.borrow_book("M-001", "1234567891", on_date=date(2026, 1, 3))

    # Act
    favourite = library.most_borrowed_book()

    # Assert
    assert favourite.isbn == "1234567890"


def test_a_library_without_any_loans_has_no_most_borrowed_book(library):
    # Act
    favourite = library.most_borrowed_book()

    # Assert
    assert favourite is None
