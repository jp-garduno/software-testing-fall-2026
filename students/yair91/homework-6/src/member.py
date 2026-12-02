"""Member entity for the library management system."""

from typing import Optional

from src.categories import STUDENT, borrow_limit_for


class Member:
    """A library member and the books they are holding."""

    def __init__(
        self,
        member_id: str,
        name: str,
        max_borrow_limit: Optional[int] = None,
        category: str = STUDENT,
    ) -> None:
        self.member_id = member_id
        self.name = name
        self.category = category
        self.borrowed_books: list[str] = []
        category_limit = borrow_limit_for(category)
        self.max_borrow_limit = category_limit if max_borrow_limit is None else max_borrow_limit

    def can_borrow(self) -> bool:
        """Return True while the member is below their borrow limit."""
        return len(self.borrowed_books) < self.max_borrow_limit

    def add_borrowed_book(self, isbn: str) -> None:
        """Record that the member took a copy of isbn."""
        if not self.can_borrow():
            raise ValueError(f"member {self.member_id} is at their borrow limit")
        self.borrowed_books.append(isbn)

    def return_book(self, isbn: str) -> None:
        """Drop isbn from the books the member is holding."""
        if isbn not in self.borrowed_books:
            raise ValueError(f"member {self.member_id} is not holding {isbn}")
        self.borrowed_books.remove(isbn)
