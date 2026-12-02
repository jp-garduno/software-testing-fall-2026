"""Library catalogue and lending operations."""

from src.book import Book
from src.member import Member


class Library:
    """The catalogue, the members and the lending rules between them."""

    def __init__(self) -> None:
        self.catalog: dict[str, Book] = {}
        self.members: dict[str, Member] = {}

    def add_book(self, book: Book) -> None:
        """Add a book to the catalogue."""
        if book.isbn in self.catalog:
            raise ValueError(f"isbn {book.isbn} is already in the catalogue")
        self.catalog[book.isbn] = book

    def get_available_books(self) -> list[Book]:
        """Return the books with at least one copy on the shelf."""
        return [book for book in self.catalog.values() if book.is_available()]

    def register_member(self, member: Member) -> None:
        """Register a member so they can borrow from the catalogue."""
        self.members[member.member_id] = member

    def find_member(self, member_id: str) -> Member:
        """Return the registered member with this id."""
        if member_id not in self.members:
            raise ValueError(f"unknown member {member_id}")
        return self.members[member_id]

    def find_book(self, isbn: str) -> Book:
        """Return the catalogue book with this isbn."""
        if isbn not in self.catalog:
            raise ValueError(f"unknown book {isbn}")
        return self.catalog[isbn]

    def borrow_book(self, member_id: str, isbn: str) -> None:
        """Lend one copy of isbn to the member."""
        member = self.find_member(member_id)
        book = self.find_book(isbn)
        if not member.can_borrow():
            raise ValueError(f"member {member_id} is at their borrow limit")
        book.borrow()
        member.add_borrowed_book(isbn)

    def return_book(self, member_id: str, isbn: str) -> None:
        """Take one copy of isbn back from the member."""
        member = self.find_member(member_id)
        book = self.find_book(isbn)
        member.return_book(isbn)
        book.return_copy()

    def _search(self, term: str, field: str) -> list[Book]:
        """Return the catalogue books whose field contains term, ignoring case."""
        needle = term.lower()
        return [book for book in self.catalog.values() if needle in getattr(book, field).lower()]

    def search_by_title(self, title: str) -> list[Book]:
        """Return the catalogue books whose title contains title, ignoring case."""
        return self._search(title, "title")

    def search_by_author(self, author: str) -> list[Book]:
        """Return the catalogue books whose author contains author, ignoring case."""
        return self._search(author, "author")
