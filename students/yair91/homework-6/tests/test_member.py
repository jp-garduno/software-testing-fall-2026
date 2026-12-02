"""Tests for the Member entity."""

import pytest

from src.member import Member


def test_member_with_id_and_name_stores_them():
    # Arrange / Act
    member = Member("M-001", "Emmanuel Arias")

    # Assert
    assert (member.member_id, member.name) == ("M-001", "Emmanuel Arias")


def test_new_member_starts_with_no_borrowed_books():
    # Arrange / Act
    member = Member("M-001", "Emmanuel Arias")

    # Assert
    assert member.borrowed_books == []


def test_member_without_an_explicit_limit_may_hold_three_books():
    # Arrange / Act
    member = Member("M-001", "Emmanuel Arias")

    # Assert
    assert member.max_borrow_limit == 3


def test_member_holding_no_books_can_borrow():
    # Arrange
    member = Member("M-001", "Emmanuel Arias")

    # Act
    allowed = member.can_borrow()

    # Assert
    assert allowed is True


def test_member_given_a_borrowed_book_records_its_isbn():
    # Arrange
    member = Member("M-001", "Emmanuel Arias")

    # Act
    member.add_borrowed_book("1234567890")

    # Assert
    assert member.borrowed_books == ["1234567890"]


def test_member_at_their_limit_cannot_borrow():
    # Arrange
    member = Member("M-001", "Emmanuel Arias", max_borrow_limit=2)
    member.add_borrowed_book("1234567890")
    member.add_borrowed_book("1234567891")

    # Act
    allowed = member.can_borrow()

    # Assert
    assert allowed is False


def test_member_at_their_limit_rejects_another_borrowed_book():
    # Arrange
    member = Member("M-001", "Emmanuel Arias", max_borrow_limit=1)
    member.add_borrowed_book("1234567890")

    # Act / Assert
    with pytest.raises(ValueError):
        member.add_borrowed_book("1234567891")


def test_member_returning_a_held_book_drops_its_isbn():
    # Arrange
    member = Member("M-001", "Emmanuel Arias")
    member.add_borrowed_book("1234567890")

    # Act
    member.return_book("1234567890")

    # Assert
    assert member.borrowed_books == []


def test_member_returning_a_book_they_never_borrowed_is_rejected():
    # Arrange
    member = Member("M-001", "Emmanuel Arias")

    # Act / Assert
    with pytest.raises(ValueError, match="is not holding"):
        member.return_book("1234567890")
