# Homework 6: TDD Feature Development

A library management system built test first. Every line of `src/` exists
because a test failed without it, and the commit history is the record of that.

**Author**: Emmanuel Arias (`yair91`) · Module 6 · Fall 2026

## Results

```
51 passed in 0.03s
Coverage of src/   100 % statements (165/165) and 100 % branches (26/26)
Pylint             10.00/10
Commits            115 (50 red, 51 green, 9 refactor, 4 docs, 1 skeleton)
```

| Part | Deliverable | Where |
| --- | --- | --- |
| 1 · Core implementation | `Book`, `Member`, `Library` | `src/book.py`, `src/member.py`, `src/library.py` · 33 tests |
| 2 · TDD documentation | 6 Red-Green-Refactor cycles | [`docs/tdd-process.md`](docs/tdd-process.md) |
| 3 · Advanced features | late fees, member categories, borrowing history | `src/fees.py`, `src/categories.py`, `src/history.py` · 18 tests |
| 4 · Coverage and quality | statement and branch report | [`coverage/index.html`](coverage/index.html), [`coverage/coverage.txt`](coverage/coverage.txt) |
| 5 · Reflection | 654 words | [`docs/reflection.md`](docs/reflection.md) |

## Prerequisites

- Python 3.11 or newer.
- The packages in `requirements.txt`.

## Installation

```bash
cd students/yair91/homework-6
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Running the tests

```bash
pytest
```

`pytest.ini` puts the homework folder and `src/` on the import path, so the
tests run from this directory with no environment setup.

With coverage, the way the numbers above were measured:

```bash
pytest --cov=src --cov-branch --cov-report=term-missing
```

A browsable report, line by line:

```bash
pytest --cov=src --cov-branch --cov-report=html:coverage
open coverage/index.html         # Linux: xdg-open
```

Style, with the course configuration:

```bash
pylint $(find . -name '*.py') --rcfile ../../../.github/grading/pylintrc
```

## Reading the commit history

The history is a graded deliverable, so each commit is one phase of one cycle
and nothing else. The phase label sits inside the Conventional Commits subject
the repository requires:

| Phase | Subject | What the commit contains |
| --- | --- | --- |
| RED | `test(homework-6): red - ...` | one new failing test, nothing else |
| GREEN | `feat(homework-6): green - ...` | the smallest code that makes it pass |
| REFACTOR | `refactor(homework-6): refactor - ...` | a change with the same behaviour and the same passing tests |

To read it as cycles:

```bash
git log --oneline --reverse origin/main..HEAD
```

Every red commit was run before it was committed and really failed; every green
and refactor commit was run and really passed. `docs/tdd-process.md` quotes the
failure output of six of them.

## The system

### Book

ISBN, title, author and two counters: `total_copies` and `available_copies`.
A book validates its own ISBN (10 or 13 digits) and refuses a blank title.
`borrow()` and `return_copy()` both refuse to push the counters out of range.

### Member

An id, a name, the ISBNs they are holding, and a borrow limit that comes from
their category. `can_borrow()` asks; `add_borrowed_book()` enforces.

### Library

The catalogue, the members, the open loans and the history. It lends, takes
books back, prices overdue loans, searches by title or author and lists what is
on the shelf. ISBNs it does not know and members it has not registered are
rejected with a `ValueError` that names them.

### Late fees

A loan is due 14 days after it is taken out. Every day past the due date costs
the member's category rate, and a loan returned early or on time costs nothing.
Dates are arguments that default to today, so fees can be asked about any day
and no test needs a clock.

### Member categories

| Category | Books at once | Cost of one overdue day |
| --- | --- | --- |
| Student | 3 | $1.00 |
| Faculty | 5 | $0.25 |
| Public | 2 | $1.50 |

`student` is the default, which is why the default limit is 3. A category the
library does not run is rejected when the member is created.

### Borrowing history

Every borrow and return is recorded with its date and the fee it was charged.
`member_history()` reports one member's entries and `most_borrowed_book()`
answers which title has gone out most often, or `None` before anything is lent.

## Test layout

| File | Tests | Covers |
| --- | --- | --- |
| `tests/test_book.py` | 12 | copies, availability, borrow and return guards, validation |
| `tests/test_member.py` | 9 | held books, the borrow limit, returns |
| `tests/test_library.py` | 12 | catalogue, registration, lending, returns, search |
| `tests/test_late_fees.py` | 7 | due dates, overdue days, fees per loan and per member |
| `tests/test_member_categories.py` | 6 | limits and fee rates per category |
| `tests/test_history.py` | 5 | borrow and return records, per-member reports, statistics |

`tests/conftest.py` holds the `clean_code`, `member` and `library` fixtures that
most tests build on. Tests are independent: each one gets a fresh library, and
the suite passes in any order.

## Notes

- The suite needs no network, no database and no clock. 0.03 seconds for 51
  tests is why the refactor phases were cheap.
- Nothing is skipped and nothing is commented out.
- `docs/tdd-process.md` also records the two places where the discipline bent:
  a test that passed before the code existed, and one guard that reached the
  code without a failing test first.
