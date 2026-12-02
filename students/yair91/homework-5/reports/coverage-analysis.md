# Coverage Analysis — TaskFlow

All figures below come from the runs stored in [`logs/`](logs/). The command
behind the summary is, from `students/yair91/homework-5/`:

```bash
pytest -q --cov=src --cov-branch --cov-report=term-missing --cov-report=html
```

Environment: coverage.py 7.18.0, pytest 9.2.0, Python 3.14.5 on macOS. The
course CI runs the same suite on Python 3.11; the code avoids syntax newer
than 3.9 so both work.

## Coverage Summary

| Metric             | Threshold | Achieved     | Status |
| ------------------ | --------- | ------------ | ------ |
| Statement coverage | 80%       | 100% (292/292) | Pass |
| Branch coverage    | 80%       | 100% (94/94)   | Pass |
| Function coverage  | 80%       | 100% (44/44)   | Pass |
| Line coverage      | 80%       | 100% (292/292) | Pass |

Statement and line coverage are the same number here: coverage.py measures
executable lines, and `src/` has no multi-statement lines. Function coverage
is read from the Functions tab of the HTML report, which lists 44 regions in
`src/` and reports every one of them at 100%.

## Coverage by File

| File                       | Statements | Branches  | Functions | Missing |
| -------------------------- | ---------- | --------- | --------- | ------- |
| `src/__init__.py`          | 100% (0)   | n/a (0)   | 100% (1)  | none    |
| `src/task.py`              | 100% (109) | 100% (38) | 100% (16) | none    |
| `src/task_repository.py`   | 100% (30)  | 100% (2)  | 100% (8)  | none    |
| `src/notification_service.py` | 100% (37) | 100% (12) | 100% (5) | none  |
| `src/task_service.py`      | 100% (116) | 100% (42) | 100% (14) | none    |
| **Total**                  | **100% (292)** | **100% (94)** | **100% (44)** | **none** |

The function column counts the regions coverage.py lists on the Functions tab,
which includes one region per module for code outside any function.

Suite size and cost:

| Suite                                | Tests | What it covers |
| ------------------------------------ | ----- | -------------- |
| `tests/test_task_unit.py`            | 56    | Task model in isolation |
| `tests/test_task_service_integration.py` | 34 | Service with doubles, and service over the real repository |
| `tests/test_mocking.py`              | 25    | Stubs, mocks, a fake repository, injected failures |
| `tests/test_coverage_edge_cases.py`  | 40    | Repository persistence, retry loop, date filters |
| **Total**                            | **155** | 0.16 s for the whole suite |

## How the Coverage Goals Were Reached

The suites were written in the order above and coverage was measured after
each one. The real progression is in
[`logs/coverage-progression.txt`](logs/coverage-progression.txt):

| After adding                         | Statement + branch coverage of `src/` |
| ------------------------------------ | ------------------------------------- |
| `test_task_unit.py`                  | 51% (134 statements missed) |
| `test_task_service_integration.py`   | 87% (36 missed, 3 partial branches) |
| `test_mocking.py`                    | 95% (11 missed, 4 partial branches) |
| `test_coverage_edge_cases.py`        | 100% (0 missed, 0 partial) |

What each step actually bought:

1. **Unit tests on the model** took `src/task.py` straight to 100% statement
   and branch coverage, but the whole project only to 51%: the model is a
   third of the code, and a unit test that never builds a service cannot
   touch the other two thirds.
2. **Integration tests with doubles** closed most of `task_service.py`
   (16% to 92%) and, because the second class in that file drives a real
   `TaskRepository` over an in-memory database, also took the repository from
   38% to 94%. Mocking the repository alone would have left it at 38%.
3. **Failure injection** in `test_mocking.py` closed the error branches in the
   service and raised the notification gateway from 24% to 73%, because
   making the gateway fail is the only way to reach the code that handles a
   failure.
4. **The targeted suite** closed what was left, which was exactly three
   things, all of them listed below.

### The gaps that were left at 95%, and how they were closed

| Lines at 95%                          | Code                                  | Test that closed it |
| ------------------------------------- | ------------------------------------- | ------------------- |
| `notification_service.py` 40          | `raise ValueError("max_attempts must be at least 1")` | `test_a_retry_budget_below_one_is_rejected_at_construction` |
| `notification_service.py` 54          | invalid e-mail recipient guard        | `test_send_email_with_an_invalid_recipient_never_calls_the_gateway` |
| `notification_service.py` 66-70       | the whole `send_sms` validation and call | `TestNotificationRetries` SMS tests |
| `task_repository.py` 75-76            | `except (ConnectionError, TimeoutError, OSError)` to `DatabaseError` | `test_every_operation_translates_a_transport_failure` (5 cases) |
| `task_service.py` 193, 195            | the two `continue` statements of the due-date window | `TestSearchDateFilters` (8 cases) |

None of these are exotic. They are the paths that only exist for things that
go wrong, which is precisely the code that never runs while the test suite
only describes the happy day.

## Untested Code Paths

No statement and no branch in `src/` is left uncovered, so there is nothing to
exclude or justify under `# pragma: no cover`. What is worth stating is what
is deliberately **not in `src/`**, and therefore not measured:

### The real database driver

`TaskRepository` takes a database client by injection and the submission ships
no concrete one. Writing an SQLite or Postgres adapter would add code whose
only honest test needs a running database, which is system-test territory
(module 8), not unit or integration testing. The repository is still fully
covered because the contract it depends on — `insert`, `update`, `select_one`,
`select_all`, `delete`, and transport errors — is exercised through
`FakeDatabase` in `tests/conftest.py`, including the failure of every single
operation.

**Risk**: low for the repository logic, real for the adapter that does not
exist yet. The first integration with a real driver should be covered by its
own tests.

### The real e-mail and SMS gateways

Same reasoning. `NotificationService` takes `email_client` and `sms_client`,
and the suite drives both with doubles whose `send` raises `ConnectionError`,
`TimeoutError` or `OSError`. An SMTP client is not part of the assignment and
would make the suite slow and flaky.

**Risk**: low. The retry policy, the attempt budget and the error chaining are
all covered; only the wire protocol is not.

### Logging output

`LOGGER.warning(...)` fires in the retry loop and in both `_notify_*` helpers
and the lines are covered, but no test asserts on the message text. Asserting
on log strings couples tests to wording that is meant to change freely.

**Risk**: very low, no functional impact.

### What 100% coverage does not prove

Coverage says a line ran, not that a test would notice the line being wrong.
Seven single-edit mutants were introduced into `src/` to check that, one at a
time, with the full suite run against each and the file restored afterwards
(see [`logs/mutation-checks.txt`](logs/mutation-checks.txt)).

| Mutant | Change                                               | Result |
| ------ | ---------------------------------------------------- | ------ |
| M1 | `is_overdue`: `>` to `>=`                                 | killed, 1 test |
| M2 | `can_transition`: drop the ARCHIVED terminal guard        | killed, 2 tests |
| M3 | `create_task`: notify before saving                       | killed, 3 tests |
| M4 | `_deliver`: `attempt < max_attempts` to `<=`              | killed, 2 tests |
| M5 | `_apply_title`: drop the duplicate check                  | killed, 1 test |
| M6 | `search_tasks`: `due_date < after` to `<=`                | **survived**, then killed |
| M7 | `search_tasks`: `due_date > before` to `>=`               | killed, 2 tests |

M6 is the interesting one. With 100% statement and 100% branch coverage the
suite still passed with the lower bound of the date window turned from
inclusive to exclusive, because no test had a task due at exactly that
instant. Both edges of the window were already executed, so coverage had
nothing left to report. Two boundary tests were added
(`test_search_includes_a_task_due_exactly_at_the_lower_bound` and its upper
twin) and M6 now fails the suite. That gap was invisible to the coverage tool
and obvious to a five-minute mutation check.

## Evidence

| Screenshot | What it shows |
| ---------- | ------------- |
| [`screenshots/coverage-summary.png`](screenshots/coverage-summary.png) | terminal output of the coverage run: 292 statements, 94 branches, 0 missed |
| [`screenshots/coverage-html-report.png`](screenshots/coverage-html-report.png) | `htmlcov/index.html`, per-file statement and branch columns |
| [`screenshots/coverage-html-source.png`](screenshots/coverage-html-source.png) | the annotated `src/task_service.py` page: 116 statements, 0 missing, 0 partial |
| [`screenshots/test-execution.png`](screenshots/test-execution.png) | the end of `pytest -v`: 155 passed in 0.16 s |

Raw output for every number above is in [`logs/`](logs/):
`pytest-verbose.txt`, `coverage-term-missing.txt`, `coverage-progression.txt`,
`mutation-checks.txt` and `pylint.txt` (10.00/10 with the course
configuration). `htmlcov/` itself is regenerated on every run and is in
`.gitignore`, as the assignment requires.
