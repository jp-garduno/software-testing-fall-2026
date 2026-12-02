"""Library catalogue and lending operations."""

from datetime import date
from typing import Optional

from src.book import Book
from src.categories import daily_fee_rate_for
from src.fees import late_fee
from src.history import BorrowingHistory
from src.member import Member


class Library:
    """The catalogue, the members and the lending rules between them."""

    def __init__(self) -> None:
        self.catalog: dict[str, Book] = {}
        self.members: dict[str, Member] = {}
        self.loans: dict[tuple[str, str], date] = {}
        self.history = BorrowingHistory()

    @staticmethod
    def _loan_day(on_date: Optional[date]) -> date:
        """Return the day a lending operation happens on, defaulting to today."""
        return on_date or date.today()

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

    def borrow_book(self, member_id: str, isbn: str, on_date: Optional[date] = None) -> None:
        """Lend one copy of isbn to the member."""
        member = self.find_member(member_id)
        book = self.find_book(isbn)
        if not member.can_borrow():
            raise ValueError(f"member {member_id} is at their borrow limit")
        book.borrow()
        member.add_borrowed_book(isbn)
        borrowed_on = self._loan_day(on_date)
        self.loans[(member_id, isbn)] = borrowed_on
        self.history.record_borrow(member_id, isbn, borrowed_on)

    def late_fee_for_loan(self, member_id: str, isbn: str, on_date: Optional[date] = None) -> float:
        """Return the fee a member owes for one loan they still hold."""
        member = self.find_member(member_id)
        if (member_id, isbn) not in self.loans:
            raise ValueError(f"member {member_id} has no open loan of {isbn}")
        borrowed_on = self.loans[(member_id, isbn)]
        return late_fee(borrowed_on, self._loan_day(on_date), daily_fee_rate_for(member.category))

    def late_fees_for_member(self, member_id: str, on_date: Optional[date] = None) -> float:
        """Return the fees a member owes across every loan they still hold."""
        self.find_member(member_id)
        owed = sum(
            self.late_fee_for_loan(member_id, isbn, on_date)
            for borrower, isbn in self.loans
            if borrower == member_id
        )
        return round(owed, 2)

    def return_book(self, member_id: str, isbn: str, on_date: Optional[date] = None) -> float:
        """Take one copy of isbn back from the member and return the fee charged."""
        member = self.find_member(member_id)
        book = self.find_book(isbn)
        returned_on = self._loan_day(on_date)
        charged = self.late_fee_for_loan(member_id, isbn, returned_on)
        member.return_book(isbn)
        book.return_copy()
        del self.loans[(member_id, isbn)]
        self.history.record_return(member_id, isbn, returned_on, charged)
        return charged

    def member_history(self, member_id: str) -> list[dict]:
        """Return everything the history holds about one member."""
        return self.history.for_member(member_id)

    def most_borrowed_book(self) -> Optional[Book]:
        """Return the book members borrowed most often, or None when nothing was lent."""
        isbn = self.history.most_borrowed_isbn()
        return None if isbn is None else self.find_book(isbn)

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
