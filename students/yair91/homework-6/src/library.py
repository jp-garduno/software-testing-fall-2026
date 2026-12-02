"""Library catalogue and lending operations."""

from src.book import Book


class Library:
    """The catalogue, the members and the lending rules between them."""

    def __init__(self) -> None:
        self.catalog: dict[str, Book] = {}

    def add_book(self, book: Book) -> None:
        """Add a book to the catalogue."""
        if book.isbn in self.catalog:
            raise ValueError(f"isbn {book.isbn} is already in the catalogue")
        self.catalog[book.isbn] = book

    def get_available_books(self) -> list[Book]:
        """Return the books with at least one copy on the shelf."""
        return [book for book in self.catalog.values() if book.is_available()]
