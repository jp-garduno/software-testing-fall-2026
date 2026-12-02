# TDD Process Log

Six Red-Green-Refactor cycles, written down as they happened. Every failure
message below is copied from the pytest run of the commit that introduced the
test, trimmed to the part that matters.

## How the history is labelled

The course repository requires Conventional Commits, so the phase of each cycle
goes inside the subject instead of replacing it:

| Phase | Commit subject |
| --- | --- |
| RED | `test(homework-6): red - <behaviour the test asks for>` |
| GREEN | `feat(homework-6): green - <the smallest code that answers it>` |
| REFACTOR | `refactor(homework-6): refactor - <what was cleaned up>` |

115 commits in all: 50 red, 51 green, 9 refactor, 4 that add these documents and
the coverage report, and the one chore that created the project skeleton.

---

## Cycle #1: Book availability

### RED Phase

**Test Written**:

```python
def test_book_with_copies_on_the_shelf_is_available():
    # Arrange
    book = Book("1234567890", "Clean Code", "Robert C. Martin", copies=1)

    # Act
    available = book.is_available()

    # Assert
    assert available is True
```

**Test Result**: FAIL - the method does not exist yet.

```
>       available = book.is_available()
E       AttributeError: 'Book' object has no attribute 'is_available'
1 failed, 3 passed in 0.01s
```

### GREEN Phase

**Code Written**: the smallest body that answers the one test on the table.

```python
    def is_available(self) -> bool:
        """Return True while at least one copy is on the shelf."""
        return True
```

**Test Result**: PASS - 4 passed in 0.00s

Writing `return True` felt silly, and that was the point: the next test is the
one that makes the real rule necessary.

```python
def test_book_without_copies_on_the_shelf_is_not_available():
    # Arrange
    book = Book("1234567890", "Clean Code", "Robert C. Martin", copies=0)

    # Act
    available = book.is_available()

    # Assert
    assert available is False
```

```
>       assert available is False
E       assert True is False
1 failed, 4 passed in 0.01s
```

The second green phase replaced the constant with the rule:

```python
        return self.available_copies > 0
```

**Test Result**: PASS - 5 passed in 0.01s

### REFACTOR Phase

**Improvements Made**: none. Two lines of code and nothing repeated yet.

**Design Decision**: `is_available()` returns a boolean rather than the number
of copies left. A caller that wants the count already has `available_copies`,
and a method named like a question should answer yes or no.

---

## Cycle #2: Refusing a return nobody borrowed

### RED Phase

**Test Written**:

```python
def test_book_with_every_copy_on_the_shelf_rejects_a_return():
    # Arrange
    book = Book("1234567890", "Clean Code", "Robert C. Martin", copies=2)

    # Act / Assert
    with pytest.raises(ValueError):
        book.return_copy()
```

**Test Result**: FAIL - `return_copy()` happily pushed the count above the
number of copies the library owns.

```
>       with pytest.raises(ValueError):
E       Failed: DID NOT RAISE ValueError
1 failed, 8 passed in 0.02s
```

### GREEN Phase

**Code Written**:

```python
    def return_copy(self) -> None:
        """Put one copy back on the shelf."""
        if self.available_copies >= self.total_copies:
            raise ValueError(f"every copy of {self.isbn} is already on the shelf")
        self.available_copies += 1
```

**Test Result**: PASS - 9 passed in 0.01s

### REFACTOR Phase

**Improvements Made**: `available_copies >= total_copies` is an arithmetic
accident, not a sentence about a library. I added a read-only property and let
the guard use it:

```python
    @property
    def copies_on_loan(self) -> int:
        """Return how many copies are out with members right now."""
        return self.total_copies - self.available_copies

    def return_copy(self) -> None:
        """Put one copy back on the shelf."""
        if self.copies_on_loan == 0:
            raise ValueError(f"every copy of {self.isbn} is already on the shelf")
        self.available_copies += 1
```

**Test Result**: PASS - 9 passed in 0.01s, the same nine as before the change.

**Design Decision**: the property is derived instead of stored. Two counters
that have to agree with each other are two chances to disagree.

---

## Cycle #3: ISBN and title validation

### RED Phase

**Test Written**:

```python
def test_book_with_an_isbn_of_the_wrong_length_is_rejected():
    # Act / Assert
    with pytest.raises(ValueError):
        Book("12345", "Clean Code", "Robert C. Martin")
```

**Test Result**: FAIL - the constructor took anything at all.

```
>       with pytest.raises(ValueError):
E       Failed: DID NOT RAISE ValueError
1 failed, 9 passed in 0.02s
```

### GREEN Phase

**Code Written**:

```python
        if len(isbn) not in (10, 13):
            raise ValueError(f"isbn must be 10 or 13 digits, got {isbn!r}")
```

**Test Result**: PASS - 10 passed in 0.03s

Two more cycles followed the same shape: `"12345abcde"` is ten characters long
and passed the length check, which drove `or not isbn.isdigit()`, and a title of
`"   "` drove `if not title.strip()`.

### REFACTOR Phase

**Improvements Made**: the constructor had become three rules wearing a
constructor's clothes. I moved each rule into a named module-level function and
gave the pair of lengths a name:

```python
ISBN_LENGTHS = (10, 13)


def validate_isbn(isbn: str) -> None:
    """Raise ValueError unless the isbn is 10 or 13 digits."""
    if len(isbn) not in ISBN_LENGTHS or not isbn.isdigit():
        raise ValueError(f"isbn must be 10 or 13 digits, got {isbn!r}")
```

**Test Result**: PASS - 12 passed in 0.01s

**Design Decision**: the validators are module-level and public, so a future
import form or catalogue loader can check an ISBN without building a `Book`
first.

---

## Cycle #4: The borrow limit

### RED Phase

**Test Written**:

```python
def test_member_at_their_limit_cannot_borrow():
    # Arrange
    member = Member("M-001", "Emmanuel Arias", max_borrow_limit=2)
    member.add_borrowed_book("1234567890")
    member.add_borrowed_book("1234567891")

    # Act
    allowed = member.can_borrow()

    # Assert
    assert allowed is False
```

**Test Result**: FAIL - `can_borrow()` was still the `return True` stub the
previous cycle had been happy with.

```
>       assert allowed is False
E       assert True is False
1 failed, 17 passed in 0.02s
```

### GREEN Phase

**Code Written**:

```python
        return len(self.borrowed_books) < self.max_borrow_limit
```

**Test Result**: PASS - 18 passed in 0.01s

Knowing the limit is not the same as enforcing it, so the next red asked for the
refusal itself:

```
>       with pytest.raises(ValueError):
E       Failed: DID NOT RAISE ValueError
1 failed, 18 passed in 0.02s
```

```python
    def add_borrowed_book(self, isbn: str) -> None:
        """Record that the member took a copy of isbn."""
        if not self.can_borrow():
            raise ValueError(f"member {self.member_id} is at their borrow limit")
        self.borrowed_books.append(isbn)
```

**Test Result**: PASS - 19 passed in 0.01s

### REFACTOR Phase

**Improvements Made**: the default limit was a bare `3` in the signature. It
became `DEFAULT_BORROW_LIMIT`, which is where the Member Categories feature
later hooked in without touching the constructor's shape.

**Design Decision**: `can_borrow()` asks and `add_borrowed_book()` enforces.
Keeping the question separate from the refusal is what let `Library` check
whether a loan is allowed before it takes a copy off the shelf, which is exactly
the bug cycle #5 found.

### A test that passed on the first run

One test in this group never went red. I had written:

```python
    with pytest.raises(ValueError):
        member.return_book("1234567890")
```

and it passed immediately, because `list.remove` raises `ValueError` by itself.
A test that passes before the code exists is not testing my code, so I asked for
the message the library should produce instead:

```
>       with pytest.raises(ValueError, match="is not holding"):
E       AssertionError: Regex pattern did not match.
E         Expected regex: 'is not holding'
E         Actual message: 'list.remove(x): x not in list'
1 failed, 20 passed in 0.02s
```

That failure is the honest one, and the green phase answers it with a domain
error rather than a leaked list error.

---

## Cycle #5: Lending in the right order

### RED Phase

**Test Written**:

```python
def test_library_lending_past_the_member_limit_leaves_the_copy_on_the_shelf(library, clean_code):
    # Arrange
    strict = Member("M-002", "Ana Lopez", max_borrow_limit=1)
    library.register_member(strict)
    library.add_book(Book("1234567891", "Refactoring", "Martin Fowler", copies=2))
    library.borrow_book("M-002", "1234567891")

    # Act
    with pytest.raises(ValueError, match="borrow limit"):
        library.borrow_book("M-002", "1234567890")

    # Assert
    assert clean_code.available_copies == 2
```

**Test Result**: FAIL - and not for the reason I expected. The `ValueError` was
raised, so a test that only checked the exception would have been green. The
copy had already left the shelf.

```
>       assert clean_code.available_copies == 2
E       assert 1 == 2
E        +  where 1 = <src.book.Book object at 0x103d21b50>.available_copies
1 failed, 29 passed in 0.03s
```

`borrow_book` was calling `book.borrow()` before `member.add_borrowed_book()`,
so a refused loan still lost a copy.

### GREEN Phase

**Code Written**:

```python
        member = self.find_member(member_id)
        book = self.find_book(isbn)
        if not member.can_borrow():
            raise ValueError(f"member {member_id} is at their borrow limit")
        book.borrow()
        member.add_borrowed_book(isbn)
```

**Test Result**: PASS - 30 passed in 0.02s

### REFACTOR Phase

**Improvements Made**: six library tests opened with the same three lines of
setup. They moved into `tests/conftest.py` as `clean_code`, `member` and
`library` fixtures, and every test after this cycle asks for the fixtures it
needs. The two catalogue searches, which were the same comprehension over a
different attribute, later collapsed onto one `_search` helper.

**Design Decision**: checking the limit before changing anything, instead of
undoing the change afterwards, is the whole reason the test asserted on the
shelf rather than on the exception. Asserting the error message alone would have
hidden the defect.

---

## Cycle #6: Late fees

### RED Phase

**Test Written**:

```python
def test_a_loan_three_days_past_the_due_date_owes_three_dollars():
    # Act
    owed = late_fee(date(2026, 1, 1), date(2026, 1, 18))

    # Assert
    assert owed == 3.0
```

The cycle before it had driven `late_fee` into existence as `return 0.0`, which
is why this one fails with a number rather than an `AttributeError`.

**Test Result**: FAIL

```
>       assert owed == 3.0
E       assert 0.0 == 3.0
1 failed, 35 passed in 0.03s
```

### GREEN Phase

**Code Written**:

```python
def days_overdue(borrowed_on: date, on_date: date) -> int:
    """Return how many days past its due date a loan is on on_date."""
    return max((on_date - due_date(borrowed_on)).days, 0)


def late_fee(borrowed_on: date, on_date: date) -> float:
    """Return the fee owed for a loan taken on borrowed_on and still out on on_date."""
    return round(days_overdue(borrowed_on, on_date) * DAILY_LATE_FEE, 2)
```

**Test Result**: PASS - 36 passed in 0.02s

The `max(..., 0)` is there because of the earlier test, not because I thought of
it: multiplying the raw day difference by the rate would have paid members a
dollar a day for returning early, and
`test_a_loan_inside_the_lending_period_owes_no_fee` would have gone red. The
cheap test written one cycle earlier is what caught it.

### REFACTOR Phase

**Improvements Made**: `on_date or date.today()` had appeared in four places in
`Library`. It became one static helper:

```python
    @staticmethod
    def _loan_day(on_date: Optional[date]) -> date:
        """Return the day a lending operation happens on, defaulting to today."""
        return on_date or date.today()
```

Member Categories then changed what a day costs without touching this cycle's
code at all: `late_fee` grew a `daily_rate` argument and `Library` passes
`daily_fee_rate_for(member.category)`.

```
>       assert owed == 1.0
E       assert 4.0 == 1.0
1 failed, 42 passed in 0.03s
```

**Test Result**: PASS - 39 passed in 0.02s after the refactor, 44 passed once
the category rates were in.

**Design Decision**: every date is an argument with a default of today, so no
test has to mock the clock or care what day it runs on. That one choice is why
the whole suite finishes in 0.03 seconds and never needs a fixed-clock fixture.

---

## Where I broke the discipline

One guard reached `src/library.py` without a test asking for it: the
`"has no open loan"` check in `late_fee_for_loan`, which I wrote while making
the first fee test pass because a missing key would otherwise raise `KeyError`.
Coverage found it: `src/library.py` reported 98% with line 69 missing, and the
run as a whole 99%. The test that covers it is
committed as `test(homework-6): green - cover the guard against pricing a loan
that is not open`, labelled green and not red, because it passed on its first
run and pretending otherwise would be the one thing this log is for.
