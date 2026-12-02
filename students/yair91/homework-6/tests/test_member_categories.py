"""Tests for the member categories and the limits they carry."""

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
