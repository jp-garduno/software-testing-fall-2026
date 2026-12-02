"""Late fee rules for the library management system."""

from datetime import date, timedelta

LOAN_PERIOD_DAYS = 14


def due_date(borrowed_on: date) -> date:
    """Return the day a book borrowed on borrowed_on has to be back."""
    return borrowed_on + timedelta(days=LOAN_PERIOD_DAYS)
