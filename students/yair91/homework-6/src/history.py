"""Borrowing history for the library management system."""

from collections import Counter
from datetime import date
from typing import Optional

BORROW = "borrow"
RETURN = "return"


class BorrowingHistory:
    """Every borrow and return the library has recorded."""

    def __init__(self) -> None:
        self.entries: list[dict] = []

    def _record(self, event: str, member_id: str, isbn: str, on_date: date, *, fee: float) -> None:
        """Append one entry to the history."""
        self.entries.append(
            {"event": event, "member_id": member_id, "isbn": isbn, "on_date": on_date, "fee": fee}
        )

    def record_borrow(self, member_id: str, isbn: str, on_date: date) -> None:
        """Add a borrow to the history."""
        self._record(BORROW, member_id, isbn, on_date, fee=0.0)

    def record_return(self, member_id: str, isbn: str, on_date: date, fee: float) -> None:
        """Add a return, and the fee it was charged, to the history."""
        self._record(RETURN, member_id, isbn, on_date, fee=fee)

    def for_member(self, member_id: str) -> list[dict]:
        """Return the history entries that belong to one member."""
        return [entry for entry in self.entries if entry["member_id"] == member_id]

    def most_borrowed_isbn(self) -> Optional[str]:
        """Return the isbn borrowed more often than any other, or None when nothing was lent."""
        borrows = Counter(entry["isbn"] for entry in self.entries if entry["event"] == BORROW)
        if not borrows:
            return None
        return borrows.most_common(1)[0][0]
