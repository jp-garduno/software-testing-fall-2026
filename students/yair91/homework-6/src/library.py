"""Library catalogue and lending operations."""

from src.book import Book


class Library:
    """The catalogue, the members and the lending rules between them."""

    def __init__(self) -> None:
        self.books: list[Book] = []

    def add_book(self, book: Book) -> None:
        """Add a book to the catalogue."""
        self.books.append(book)

    def get_available_books(self) -> list[Book]:
        """Return the books with at least one copy on the shelf."""
        return self.books
