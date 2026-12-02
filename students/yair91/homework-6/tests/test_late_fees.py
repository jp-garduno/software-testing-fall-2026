"""Tests for the late fee rules and the fees the library charges."""

from datetime import date

from src.fees import due_date


def test_due_date_is_fourteen_days_after_the_borrow_date():
    # Act
    due = due_date(date(2026, 1, 1))

    # Assert
    assert due == date(2026, 1, 15)
