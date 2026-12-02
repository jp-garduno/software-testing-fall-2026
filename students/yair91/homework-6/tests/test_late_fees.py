"""Tests for the late fee rules and the fees the library charges."""

from datetime import date

import pytest

from src.book import Book
from src.fees import due_date, late_fee


def test_due_date_is_fourteen_days_after_the_borrow_date():
    # Act
    due = due_date(date(2026, 1, 1))

    # Assert
    assert due == date(2026, 1, 15)


def test_a_loan_inside_the_lending_period_owes_no_fee():
    # Act
    owed = late_fee(date(2026, 1, 1), date(2026, 1, 10))

    # Assert
    assert owed == 0.0


def test_a_loan_three_days_past_the_due_date_owes_three_dollars():
    # Act
    owed = late_fee(date(2026, 1, 1), date(2026, 1, 18))

    # Assert
    assert owed == 3.0


def test_library_reports_the_fee_for_one_loan_that_is_still_out(library):
    # Arrange
    library.borrow_book("M-001", "1234567890", on_date=date(2026, 1, 1))

    # Act
    owed = library.late_fee_for_loan("M-001", "1234567890", on_date=date(2026, 1, 20))

    # Assert
    assert owed == 5.0


def test_library_totals_the_fees_across_the_open_loans_of_a_member(library):
    # Arrange
    library.add_book(Book("1234567891", "Refactoring", "Martin Fowler", copies=1))
    library.borrow_book("M-001", "1234567890", on_date=date(2026, 1, 1))
    library.borrow_book("M-001", "1234567891", on_date=date(2026, 1, 3))

    # Act
    owed = library.late_fees_for_member("M-001", on_date=date(2026, 1, 20))

    # Assert
    assert owed == 8.0


def test_library_returning_a_late_book_charges_the_days_it_was_overdue(library):
    # Arrange
    library.borrow_book("M-001", "1234567890", on_date=date(2026, 1, 1))

    # Act
    charged = library.return_book("M-001", "1234567890", on_date=date(2026, 1, 18))

    # Assert
    assert charged == 3.0


def test_library_cannot_price_a_loan_the_member_does_not_hold(library):
    # Act / Assert
    with pytest.raises(ValueError, match="no open loan"):
        library.late_fee_for_loan("M-001", "1234567890", on_date=date(2026, 1, 20))
