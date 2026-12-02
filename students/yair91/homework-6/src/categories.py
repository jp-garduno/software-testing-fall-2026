"""Member categories and the limits they carry."""

STUDENT = "student"
FACULTY = "faculty"
PUBLIC = "public"

BORROW_LIMITS = {STUDENT: 3, FACULTY: 5, PUBLIC: 2}


def borrow_limit_for(category: str) -> int:
    """Return how many books a member of this category may hold at once."""
    return BORROW_LIMITS[category]
