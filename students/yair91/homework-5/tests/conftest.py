"""Shared fixtures for the TaskFlow white box suite.

The fixtures fall into three groups:

* plain data (``future_date``, ``past_date``, factories for tasks),
* doubles for the two external collaborators (``mock_repository``,
  ``mock_notification_service``) plus the service wired to them,
* a fake in-memory database and a real repository on top of it, used where
  the repository itself is the code under test.

Every fixture is function scoped, so no state leaks from one test to the next.
"""

# A fixture that builds on another one takes it as a parameter, which pylint
# reads as shadowing the fixture function of the same name.
# pylint: disable=redefined-outer-name

from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional
from unittest.mock import Mock

import pytest

from src.notification_service import NotificationService
from src.task import Task, TaskPriority, TaskStatus
from src.task_repository import TaskRepository
from src.task_service import TaskService


@pytest.fixture
def future_date() -> datetime:
    """A due date a week from now, accepted by the model."""
    return datetime.now() + timedelta(days=7)


@pytest.fixture
def past_date() -> datetime:
    """A due date a day in the past, rejected by the model."""
    return datetime.now() - timedelta(days=1)


@pytest.fixture
def todo_task(future_date: datetime) -> Task:
    """A freshly created task in the TODO state."""
    return Task("Write unit tests", "Cover the Task model", TaskPriority.MEDIUM, future_date)


@pytest.fixture
def make_overdue_task() -> Callable[..., Task]:
    """Factory for a task whose due date is already past.

    The due date is rewound after construction on purpose: the constructor
    refuses a past due date, but a task that was created last month and never
    finished is exactly the case the overdue report has to handle.
    """

    def _make(title: str = "Overdue task", priority: TaskPriority = TaskPriority.LOW) -> Task:
        task = Task(title, "", priority, datetime.now() + timedelta(days=1))
        task.due_date = datetime.now() - timedelta(days=2)
        return task

    return _make


@pytest.fixture
def mock_repository() -> Mock:
    """A repository double that answers "nothing stored" by default.

    ``save`` assigns an id the way the real repository does, so a test that
    saves and then deletes works against the double without extra setup.
    """
    repository = Mock(spec=TaskRepository)
    repository.find_by_title.return_value = None
    repository.find_by_id.return_value = None
    repository.find_all.return_value = []
    repository.delete.return_value = True

    next_id = {"value": 1}

    def _save(task: Task) -> Task:
        if task.task_id is None:
            task.task_id = next_id["value"]
            next_id["value"] += 1
        return task

    repository.save.side_effect = _save
    return repository


@pytest.fixture
def mock_notification_service() -> Mock:
    """A notification double that reports every send as delivered."""
    notifications = Mock(spec=NotificationService)
    notifications.send_email.return_value = True
    notifications.send_sms.return_value = True
    return notifications


@pytest.fixture
def task_service(mock_repository: Mock, mock_notification_service: Mock) -> TaskService:
    """The service under test, wired to both doubles."""
    return TaskService(mock_repository, mock_notification_service)


@pytest.fixture
def stored_task(mock_repository: Mock, todo_task: Task) -> Task:
    """A task the repository double returns from ``find_by_id``."""
    todo_task.task_id = 1
    mock_repository.find_by_id.return_value = todo_task
    return todo_task


class FakeDatabase:
    """In-memory stand-in for the database client.

    A fake rather than a mock: it keeps rows, assigns ids and answers queries,
    which is what the repository tests need. ``fail_on`` makes one named
    operation raise a transport error, so the error translation path can be
    reached without a mock.
    """

    def __init__(self, fail_on: Optional[str] = None) -> None:
        """Start empty, optionally failing on one operation."""
        self.rows: Dict[int, Dict[str, Any]] = {}
        self.fail_on = fail_on
        self.next_id = 1

    def insert(self, table: str, row: Dict[str, Any]) -> int:
        """Store a new row and return its id."""
        self._guard("insert", table)
        row_id = self.next_id
        self.next_id += 1
        stored = dict(row)
        stored["task_id"] = row_id
        self.rows[row_id] = stored
        return row_id

    def update(self, table: str, row_id: int, row: Dict[str, Any]) -> bool:
        """Replace an existing row."""
        self._guard("update", table)
        if row_id not in self.rows:
            return False
        stored = dict(row)
        stored["task_id"] = row_id
        self.rows[row_id] = stored
        return True

    def select_one(self, table: str, where: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Return the first row matching every key in ``where``."""
        self._guard("select_one", table)
        for row in self.rows.values():
            if all(row.get(key) == value for key, value in where.items()):
                return dict(row)
        return None

    def select_all(self, table: str) -> List[Dict[str, Any]]:
        """Return every stored row."""
        self._guard("select_all", table)
        return [dict(row) for row in self.rows.values()]

    def delete(self, table: str, row_id: int) -> bool:
        """Remove a row; returns False when it was not there."""
        self._guard("delete", table)
        return self.rows.pop(row_id, None) is not None

    def _guard(self, operation: str, table: str) -> None:
        """Raise a transport error when this operation is the configured one."""
        if table != TaskRepository.TABLE:
            raise ValueError(f"unknown table {table}")
        if self.fail_on == operation:
            raise ConnectionError("connection to the task database was reset")


@pytest.fixture
def make_database() -> Callable[..., FakeDatabase]:
    """Factory for a database client, optionally failing on one operation."""
    return FakeDatabase


@pytest.fixture
def fake_database() -> FakeDatabase:
    """A working in-memory database client."""
    return FakeDatabase()


@pytest.fixture
def repository(fake_database: FakeDatabase) -> TaskRepository:
    """A real repository on top of the in-memory database."""
    return TaskRepository(fake_database)


@pytest.fixture
def seeded_repository(repository: TaskRepository, future_date: datetime) -> TaskRepository:
    """A repository holding three tasks in three different states."""
    first = Task("Plan the sprint", "", TaskPriority.HIGH, future_date)
    second = Task("Review the pull request", "", TaskPriority.LOW, future_date)
    third = Task("Ship the release", "", TaskPriority.URGENT, future_date)
    second.status = TaskStatus.IN_PROGRESS
    third.status = TaskStatus.DONE
    for task in (first, second, third):
        repository.save(task)
    return repository
