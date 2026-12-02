# Homework 5: White Box Testing — TaskFlow

White box test suite for TaskFlow, a task management system built for this
assignment: a validated task model with a status lifecycle, a repository over
an injected database client, a notification gateway with retries, and a
service that orchestrates the three.

**Author**: Emmanuel Arias (`yair91`) · Module 5 · Fall 2026

## Objectives

- Unit test every method of the model in complete isolation
- Integrate the service with the repository and the notification gateway, with
  the external dependencies replaced by doubles
- Exceed 80% statement and 80% branch coverage, and analyse what is left
- Use mocks, stubs and fakes where each one belongs, and inject the failures
  that a real database or mail server will not produce on demand

## Results

|                                 |                        |
| ------------------------------- | ---------------------- |
| Tests                           | 155, all passing, 0.16 s |
| Statement coverage of `src/`    | 100% (292/292)         |
| Branch coverage of `src/`       | 100% (94/94)           |
| Function coverage of `src/`     | 100% (44/44)           |
| Mutants killed                  | 7 of 7                 |
| pylint, course configuration    | 10.00/10               |

| Suite                                    | Tests | Focus |
| ---------------------------------------- | ----- | ----- |
| `tests/test_task_unit.py`                | 56    | the model alone, no collaborators |
| `tests/test_task_service_integration.py` | 34    | service with doubles, and service over the real repository |
| `tests/test_mocking.py`                  | 25    | stubs, mocks, a fake repository, injected failures |
| `tests/test_coverage_edge_cases.py`      | 40    | repository persistence, the retry loop, date filters |

Numbers come from the runs stored in [`reports/logs/`](reports/logs/); the
analysis is in [`reports/coverage-analysis.md`](reports/coverage-analysis.md).

## Prerequisites

- Python 3.11 or newer (the code avoids syntax newer than 3.9, so it also runs
  on older interpreters; it was developed on 3.14.5 and CI runs it on 3.11)
- The packages in `requirements.txt`: pytest, pytest-cov, pylint

## Installation

```bash
cd students/yair91/homework-5
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Running the tests

```bash
pytest -v
```

`pytest.ini` sets `pythonpath = . src`, so a plain `pytest` finds `src/`
without exporting `PYTHONPATH`. A single suite:

```bash
pytest tests/test_task_unit.py -v
```

## Coverage reports

```bash
pytest -q --cov=src --cov-branch --cov-report=term-missing --cov-report=html
open htmlcov/index.html
```

`htmlcov/` is regenerated on every run and is not committed; the evidence kept
in the repository is [`reports/screenshots/`](reports/screenshots/) and the raw
logs under [`reports/logs/`](reports/logs/).

Code quality, with the course configuration:

```bash
pylint --rcfile=../../../.github/grading/pylintrc src tests conftest.py
```

## Project structure

```
homework-5/
├── src/
│   ├── task.py                    model, validation, lifecycle, overdue rule
│   ├── task_repository.py         CRUD over an injected database client
│   ├── notification_service.py    email and SMS with a retry budget
│   └── task_service.py            business rules and orchestration
├── tests/
│   ├── conftest.py                fixtures, doubles and the fake database
│   ├── test_task_unit.py          part 1
│   ├── test_task_service_integration.py  part 2
│   ├── test_mocking.py            part 4
│   └── test_coverage_edge_cases.py       part 3
├── reports/
│   ├── coverage-analysis.md       metrics, gaps, mutation results
│   ├── analysis-report.md         part 5
│   ├── reflection.md              Canvas reflection
│   ├── logs/                      raw pytest, coverage, pylint and mutation output
│   └── screenshots/               coverage and test execution evidence
├── conftest.py                    puts the submission root on sys.path
├── pytest.ini
└── requirements.txt
```

## Features implemented

- Task model with title, description, priority and due-date validation, the
  TODO to IN_PROGRESS to DONE to ARCHIVED lifecycle with ARCHIVED terminal,
  overdue detection, priority comparison and row serialisation
- Repository with insert-or-update, lookup by id and by exact title, listing
  and delete, translating any driver transport failure into `DatabaseError`
- Notification gateway with per-channel validation, a retry budget and an
  injected sleep function, raising `NotificationError` when every attempt fails
- Service with unique titles, archived tasks frozen, soft delete by archiving
  and an unrecoverable purge, the overdue sweep with SMS escalation for urgent
  tasks, combined search filters and priority sorting
- Persist-then-notify ordering everywhere: a write that failed is never
  announced, and a notification that failed never undoes a write

## Design notes

- **The clock is a dependency.** Every timestamp goes through
  `src.task.current_time()`, so tests patch that function instead of waiting.
- **The repository is real, the driver is not.** The assignment suggests
  repository methods that raise `NotImplementedError` and are mocked wholesale.
  Here the repository is implemented over an injected database client, and the
  client is what gets substituted. The service tests still replace the whole
  repository with `Mock(spec=TaskRepository)`, so both styles are exercised.
- **Descriptions over 500 characters are rejected, not truncated**, so the
  limit behaves like every other validation rule in the model.
