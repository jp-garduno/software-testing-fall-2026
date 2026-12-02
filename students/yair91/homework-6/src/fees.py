"""Late fee rules for the library management system."""

from datetime import date, timedelta

LOAN_PERIOD_DAYS = 14
DAILY_LATE_FEE = 1.00


def due_date(borrowed_on: date) -> date:
    """Return the day a book borrowed on borrowed_on has to be back."""
    return borrowed_on + timedelta(days=LOAN_PERIOD_DAYS)


def days_overdue(borrowed_on: date, on_date: date) -> int:
    """Return how many days past its due date a loan is on on_date."""
    return max((on_date - due_date(borrowed_on)).days, 0)


def late_fee(borrowed_on: date, on_date: date, daily_rate: float = DAILY_LATE_FEE) -> float:
    """Return the fee owed for a loan taken on borrowed_on and still out on on_date."""
    return round(days_overdue(borrowed_on, on_date) * daily_rate, 2)
