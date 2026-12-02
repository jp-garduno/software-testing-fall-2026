"""Late fee rules for the library management system."""

from datetime import date, timedelta

LOAN_PERIOD_DAYS = 14


def due_date(borrowed_on: date) -> date:
    """Return the day a book borrowed on borrowed_on has to be back."""
    return borrowed_on + timedelta(days=LOAN_PERIOD_DAYS)


def late_fee(borrowed_on: date, on_date: date) -> float:
    """Return the fee owed for a loan taken on borrowed_on and still out on on_date."""
    return 0.0
