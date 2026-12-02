"""Tests for the Library catalogue and its lending operations."""

import pytest

from src.book import Book
from src.library import Library


def test_library_with_one_added_book_lists_it_as_available():
    # Arrange
    library = Library()
    book = Book("1234567890", "Clean Code", "Robert C. Martin", copies=2)

    # Act
    library.add_book(book)

    # Assert
    assert library.get_available_books() == [book]


def test_library_with_a_duplicate_isbn_rejects_the_second_book():
    # Arrange
    library = Library()
    library.add_book(Book("1234567890", "Clean Code", "Robert C. Martin"))

    # Act / Assert
    with pytest.raises(ValueError, match="already in the catalogue"):
        library.add_book(Book("1234567890", "Clean Code", "Robert C. Martin"))
