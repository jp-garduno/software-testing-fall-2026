"""Tests for the Library catalogue and its lending operations."""

import pytest

from src.book import Book
from src.member import Member


def test_library_with_one_added_book_lists_it_as_available(library, clean_code):
    # Act
    available = library.get_available_books()

    # Assert
    assert available == [clean_code]


def test_library_with_a_duplicate_isbn_rejects_the_second_book(library):
    # Arrange
    duplicate = Book("1234567890", "Clean Code", "Robert C. Martin")

    # Act / Assert
    with pytest.raises(ValueError, match="already in the catalogue"):
        library.add_book(duplicate)


def test_library_does_not_list_a_book_with_every_copy_on_loan(library, clean_code):
    # Arrange
    clean_code.borrow()
    clean_code.borrow()

    # Act
    available = library.get_available_books()

    # Assert
    assert available == []


def test_library_with_a_registered_member_finds_them_by_id(library, member):
    # Act
    found = library.find_member("M-001")

    # Assert
    assert found is member


def test_library_lending_a_book_takes_a_copy_off_the_shelf(library, clean_code):
    # Act
    library.borrow_book("M-001", "1234567890")

    # Assert
    assert clean_code.available_copies == 1


def test_library_lending_a_book_records_it_on_the_member(library, member):
    # Act
    library.borrow_book("M-001", "1234567890")

    # Assert
    assert member.borrowed_books == ["1234567890"]


def test_library_lending_to_an_unknown_member_is_rejected(library):
    # Act / Assert
    with pytest.raises(ValueError, match="unknown member"):
        library.borrow_book("M-999", "1234567890")


def test_library_lending_an_isbn_outside_the_catalogue_is_rejected(library):
    # Act / Assert
    with pytest.raises(ValueError, match="unknown book"):
        library.borrow_book("M-001", "9999999999")


def test_library_lending_past_the_member_limit_leaves_the_copy_on_the_shelf(library, clean_code):
    # Arrange
    strict = Member("M-002", "Ana Lopez", max_borrow_limit=1)
    library.register_member(strict)
    library.add_book(Book("1234567891", "Refactoring", "Martin Fowler", copies=2))
    library.borrow_book("M-002", "1234567891")

    # Act
    with pytest.raises(ValueError, match="borrow limit"):
        library.borrow_book("M-002", "1234567890")

    # Assert
    assert clean_code.available_copies == 2


def test_library_returning_a_book_puts_the_copy_back(library, clean_code):
    # Arrange
    library.borrow_book("M-001", "1234567890")

    # Act
    library.return_book("M-001", "1234567890")

    # Assert
    assert clean_code.available_copies == 2


def test_library_search_by_title_matches_part_of_the_title_ignoring_case(library):
    # Arrange
    library.add_book(Book("1234567891", "Refactoring", "Martin Fowler"))

    # Act
    found = library.search_by_title("clean")

    # Assert
    assert [book.isbn for book in found] == ["1234567890"]


def test_library_search_by_author_matches_part_of_the_name_ignoring_case(library):
    # Arrange
    library.add_book(Book("1234567891", "Refactoring", "Martin Fowler"))

    # Act
    found = library.search_by_author("fowler")

    # Assert
    assert [book.isbn for book in found] == ["1234567891"]
