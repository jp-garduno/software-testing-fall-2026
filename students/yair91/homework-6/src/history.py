"""Borrowing history for the library management system."""

from collections import Counter
from datetime import date
from typing import Optional


class BorrowingHistory:
    """Every borrow and return the library has recorded."""

    def __init__(self) -> None:
        self.entries: list[dict] = []

    def record_borrow(self, member_id: str, isbn: str, on_date: date) -> None:
        """Add a borrow to the history."""
        self.entries.append(
            {"event": "borrow", "member_id": member_id, "isbn": isbn, "on_date": on_date, "fee": 0.0}
        )

    def for_member(self, member_id: str) -> list[dict]:
        """Return the history entries that belong to one member."""
        return [entry for entry in self.entries if entry["member_id"] == member_id]

    def record_return(self, member_id: str, isbn: str, on_date: date, fee: float) -> None:
        """Add a return, and the fee it was charged, to the history."""
        self.entries.append(
            {"event": "return", "member_id": member_id, "isbn": isbn, "on_date": on_date, "fee": fee}
        )

    def most_borrowed_isbn(self) -> Optional[str]:
        """Return the isbn borrowed more often than any other, or None when nothing was lent."""
        borrows = Counter(entry["isbn"] for entry in self.entries if entry["event"] == "borrow")
        if not borrows:
            return None
        return borrows.most_common(1)[0][0]
