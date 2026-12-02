"""Tests for the Book entity."""

import pytest

from src.book import Book


def test_book_with_required_fields_stores_them():
    # Arrange / Act
    book = Book("1234567890", "Clean Code", "Robert C. Martin")

    # Assert
    assert (book.isbn, book.title, book.author) == ("1234567890", "Clean Code", "Robert C. Martin")


def test_book_with_copies_tracks_total_copies():
    # Arrange / Act
    book = Book("1234567890", "Clean Code", "Robert C. Martin", copies=5)

    # Assert
    assert book.total_copies == 5


def test_book_with_copies_starts_with_all_copies_available():
    # Arrange / Act
    book = Book("1234567890", "Clean Code", "Robert C. Martin", copies=5)

    # Assert
    assert book.available_copies == 5


def test_book_with_copies_on_the_shelf_is_available():
    # Arrange
    book = Book("1234567890", "Clean Code", "Robert C. Martin", copies=1)

    # Act
    available = book.is_available()

    # Assert
    assert available is True


def test_book_without_copies_on_the_shelf_is_not_available():
    # Arrange
    book = Book("1234567890", "Clean Code", "Robert C. Martin", copies=0)

    # Act
    available = book.is_available()

    # Assert
    assert available is False


def test_book_borrowed_once_has_one_fewer_available_copy():
    # Arrange
    book = Book("1234567890", "Clean Code", "Robert C. Martin", copies=3)

    # Act
    book.borrow()

    # Assert
    assert book.available_copies == 2


def test_book_without_available_copies_rejects_borrow():
    # Arrange
    book = Book("1234567890", "Clean Code", "Robert C. Martin", copies=0)

    # Act / Assert
    with pytest.raises(ValueError):
        book.borrow()


def test_book_with_a_returned_copy_has_it_available_again():
    # Arrange
    book = Book("1234567890", "Clean Code", "Robert C. Martin", copies=3)
    book.borrow()

    # Act
    book.return_copy()

    # Assert
    assert book.available_copies == 3


def test_book_with_every_copy_on_the_shelf_rejects_a_return():
    # Arrange
    book = Book("1234567890", "Clean Code", "Robert C. Martin", copies=2)

    # Act / Assert
    with pytest.raises(ValueError):
        book.return_copy()


def test_book_with_an_isbn_of_the_wrong_length_is_rejected():
    # Act / Assert
    with pytest.raises(ValueError):
        Book("12345", "Clean Code", "Robert C. Martin")


def test_book_with_letters_in_the_isbn_is_rejected():
    # Act / Assert
    with pytest.raises(ValueError):
        Book("12345abcde", "Clean Code", "Robert C. Martin")


def test_book_with_a_blank_title_is_rejected():
    # Act / Assert
    with pytest.raises(ValueError):
        Book("1234567890", "   ", "Robert C. Martin")
