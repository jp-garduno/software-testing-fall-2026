"""Tests for the Library catalogue and its lending operations."""

import pytest

from src.book import Book
from src.library import Library
from src.member import Member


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


def test_library_does_not_list_a_book_with_every_copy_on_loan():
    # Arrange
    library = Library()
    book = Book("1234567890", "Clean Code", "Robert C. Martin", copies=1)
    library.add_book(book)
    book.borrow()

    # Act
    available = library.get_available_books()

    # Assert
    assert available == []


def test_library_with_a_registered_member_finds_them_by_id():
    # Arrange
    library = Library()
    member = Member("M-001", "Emmanuel Arias")

    # Act
    library.register_member(member)

    # Assert
    assert library.find_member("M-001") is member


def test_library_lending_a_book_takes_a_copy_off_the_shelf():
    # Arrange
    library = Library()
    book = Book("1234567890", "Clean Code", "Robert C. Martin", copies=2)
    library.add_book(book)
    library.register_member(Member("M-001", "Emmanuel Arias"))

    # Act
    library.borrow_book("M-001", "1234567890")

    # Assert
    assert book.available_copies == 1


def test_library_lending_a_book_records_it_on_the_member():
    # Arrange
    library = Library()
    library.add_book(Book("1234567890", "Clean Code", "Robert C. Martin", copies=2))
    member = Member("M-001", "Emmanuel Arias")
    library.register_member(member)

    # Act
    library.borrow_book("M-001", "1234567890")

    # Assert
    assert member.borrowed_books == ["1234567890"]
