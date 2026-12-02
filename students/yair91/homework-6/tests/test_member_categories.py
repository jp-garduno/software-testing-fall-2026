"""Tests for the member categories and the limits they carry."""

from src.member import Member


def test_a_faculty_member_may_hold_five_books():
    # Arrange / Act
    member = Member("M-002", "Ana Lopez", category="faculty")

    # Assert
    assert member.max_borrow_limit == 5
