"""Tests for the Member entity."""

from src.member import Member


def test_member_with_id_and_name_stores_them():
    # Arrange / Act
    member = Member("M-001", "Emmanuel Arias")

    # Assert
    assert (member.member_id, member.name) == ("M-001", "Emmanuel Arias")
