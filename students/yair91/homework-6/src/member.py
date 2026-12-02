"""Member entity for the library management system."""


class Member:
    """A library member and the books they are holding."""

    def __init__(self, member_id: str, name: str) -> None:
        self.member_id = member_id
        self.name = name
        self.borrowed_books: list[str] = []
