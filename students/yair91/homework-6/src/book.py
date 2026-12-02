"""Book entity for the library management system."""


class Book:
    """A catalogue title and the copies the library holds of it."""

    def __init__(self, isbn: str, title: str, author: str, copies: int = 1) -> None:
        if len(isbn) not in (10, 13) or not isbn.isdigit():
            raise ValueError(f"isbn must be 10 or 13 digits, got {isbn!r}")
        if not title.strip():
            raise ValueError("title is required")
        self.isbn = isbn
        self.title = title
        self.author = author
        self.total_copies = copies
        self.available_copies = copies

    @property
    def copies_on_loan(self) -> int:
        """Return how many copies are out with members right now."""
        return self.total_copies - self.available_copies

    def is_available(self) -> bool:
        """Return True while at least one copy is on the shelf."""
        return self.available_copies > 0

    def borrow(self) -> None:
        """Take one copy off the shelf."""
        if not self.is_available():
            raise ValueError(f"no copies of {self.isbn} are available")
        self.available_copies -= 1

    def return_copy(self) -> None:
        """Put one copy back on the shelf."""
        if self.copies_on_loan == 0:
            raise ValueError(f"every copy of {self.isbn} is already on the shelf")
        self.available_copies += 1
