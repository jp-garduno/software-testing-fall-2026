"""Book entity for the library management system."""

ISBN_LENGTHS = (10, 13)


def validate_isbn(isbn: str) -> None:
    """Raise ValueError unless the isbn is 10 or 13 digits."""
    if len(isbn) not in ISBN_LENGTHS or not isbn.isdigit():
        raise ValueError(f"isbn must be 10 or 13 digits, got {isbn!r}")


def validate_title(title: str) -> None:
    """Raise ValueError when the title is missing or blank."""
    if not title.strip():
        raise ValueError("title is required")


class Book:
    """A catalogue title and the copies the library holds of it."""

    def __init__(self, isbn: str, title: str, author: str, copies: int = 1) -> None:
        validate_isbn(isbn)
        validate_title(title)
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
