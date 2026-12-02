"""Tests for the Library catalogue and its lending operations."""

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
