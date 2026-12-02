"""Member categories and the limits they carry."""

STUDENT = "student"
FACULTY = "faculty"
PUBLIC = "public"

# One row per category: how many books a member may hold at once, and what one
# overdue day costs them.
CATEGORIES = {
    STUDENT: {"borrow_limit": 3, "daily_fee_rate": 1.00},
    FACULTY: {"borrow_limit": 5, "daily_fee_rate": 0.25},
    PUBLIC: {"borrow_limit": 2, "daily_fee_rate": 1.50},
}


def rules_for(category: str) -> dict:
    """Return the rules of a category, or raise when the library does not run it."""
    if category not in CATEGORIES:
        raise ValueError(f"unknown category {category}")
    return CATEGORIES[category]


def borrow_limit_for(category: str) -> int:
    """Return how many books a member of this category may hold at once."""
    return rules_for(category)["borrow_limit"]


def daily_fee_rate_for(category: str) -> float:
    """Return what a member of this category is charged for each overdue day."""
    return rules_for(category)["daily_fee_rate"]
