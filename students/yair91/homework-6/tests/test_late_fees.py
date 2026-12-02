"""Tests for the late fee rules and the fees the library charges."""

from datetime import date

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
