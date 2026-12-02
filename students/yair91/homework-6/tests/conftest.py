"""Shared fixtures for the library management system tests."""

import pytest

from src.book import Book
from src.library import Library
from src.member import Member


@pytest.fixture(name="clean_code")
def fixture_clean_code() -> Book:
    """Return a catalogue book with two copies on the shelf."""
    return Book("1234567890", "Clean Code", "Robert C. Martin", copies=2)


@pytest.fixture(name="member")
def fixture_member() -> Member:
    """Return a member who may hold up to three books."""
    return Member("M-001", "Emmanuel Arias")


@pytest.fixture(name="library")
def fixture_library(clean_code: Book, member: Member) -> Library:
    """Return a library holding one book and one registered member."""
    library = Library()
    library.add_book(clean_code)
    library.register_member(member)
    return library
