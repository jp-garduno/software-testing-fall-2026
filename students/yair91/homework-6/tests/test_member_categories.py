"""Tests for the member categories and the limits they carry."""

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
