"""Tests for the member categories and the limits they carry."""

from datetime import date

import pytest

from src.member import Member


def test_a_faculty_member_may_hold_five_books():
    # Arrange / Act
    member = Member("M-002", "Ana Lopez", category="faculty")

    # Assert
    assert member.max_borrow_limit == 5


def test_a_public_member_may_hold_two_books():
    # Arrange / Act
    member = Member("M-003", "Luis Mora", category="public")

    # Assert
    assert member.max_borrow_limit == 2


def test_a_member_in_an_unknown_category_is_rejected():
    # Act / Assert
    with pytest.raises(ValueError, match="unknown category"):
        Member("M-004", "Sofia Reyes", category="founder")


def test_a_faculty_overdue_day_costs_a_quarter_of_a_dollar(library):
    # Arrange
    library.register_member(Member("M-002", "Ana Lopez", category="faculty"))
    library.borrow_book("M-002", "1234567890", on_date=date(2026, 1, 1))

    # Act
    owed = library.late_fee_for_loan("M-002", "1234567890", on_date=date(2026, 1, 19))

    # Assert
    assert owed == 1.0


def test_a_public_overdue_day_costs_a_dollar_and_a_half(library):
    # Arrange
    library.register_member(Member("M-003", "Luis Mora", category="public"))
    library.borrow_book("M-003", "1234567890", on_date=date(2026, 1, 1))

    # Act
    owed = library.late_fee_for_loan("M-003", "1234567890", on_date=date(2026, 1, 19))

    # Assert
    assert owed == 6.0


def test_an_unknown_category_is_rejected_even_with_an_explicit_limit():
    # Act / Assert
    with pytest.raises(ValueError, match="unknown category"):
        Member("M-005", "Dario Luna", max_borrow_limit=2, category="founder")
