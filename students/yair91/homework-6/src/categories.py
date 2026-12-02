"""Member categories and the limits they carry."""

STUDENT = "student"
FACULTY = "faculty"
PUBLIC = "public"

BORROW_LIMITS = {STUDENT: 3, FACULTY: 5, PUBLIC: 2}
DAILY_FEE_RATES = {STUDENT: 1.00, FACULTY: 0.25, PUBLIC: 1.50}


def borrow_limit_for(category: str) -> int:
    """Return how many books a member of this category may hold at once."""
    if category not in BORROW_LIMITS:
        raise ValueError(f"unknown category {category}")
    return BORROW_LIMITS[category]


def daily_fee_rate_for(category: str) -> float:
    """Return what a member of this category is charged for each overdue day."""
    if category not in DAILY_FEE_RATES:
        raise ValueError(f"unknown category {category}")
    return DAILY_FEE_RATES[category]
