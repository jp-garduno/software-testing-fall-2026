"""Data access layer for tasks.

The repository holds no business rules. It turns tasks into rows, hands them
to an injected database client and turns rows back into tasks. The database
client is the external dependency, so it is the thing tests replace: the
repository itself runs for real in the tests under ``tests/``, while the
service tests replace the whole repository with a double.

The client is expected to provide ``insert``, ``update``, ``select_one``,
``select_all`` and ``delete``. Any transport failure it raises
(``ConnectionError``, ``TimeoutError`` or another ``OSError``) is translated
into :class:`DatabaseError` so callers never have to know which driver is
underneath.
"""

from typing import Any, Callable, List, Optional

from src.task import Task


class DatabaseError(RuntimeError):
    """Raised when the underlying database client fails."""


class TaskRepository:
    """CRUD and lookup operations for tasks."""

    TABLE = "tasks"

    def __init__(self, database: Any) -> None:
        """Store the database client used for every operation."""
        self.database = database

    def save(self, task: Task) -> Task:
        """Insert a new task or update an existing one.

        A task without an id is inserted and receives the id the database
        assigns; a task with an id is updated in place.
        """
        row = task.to_dict()
        if task.task_id is None:
            task.task_id = self._execute("insert", self.database.insert, self.TABLE, row)
        else:
            self._execute("update", self.database.update, self.TABLE, task.task_id, row)
        return task

    def find_by_id(self, task_id: int) -> Optional[Task]:
        """Return the task with that id, or None when there is none."""
        row = self._execute(
            "find_by_id", self.database.select_one, self.TABLE, {"task_id": task_id}
        )
        return Task.from_dict(row) if row else None

    def find_by_title(self, title: str) -> Optional[Task]:
        """Return the task with that exact title, or None when there is none."""
        row = self._execute(
            "find_by_title", self.database.select_one, self.TABLE, {"title": title}
        )
        return Task.from_dict(row) if row else None

    def find_all(self) -> List[Task]:
        """Return every stored task."""
        rows = self._execute("find_all", self.database.select_all, self.TABLE)
        return [Task.from_dict(row) for row in rows or []]

    def delete(self, task_id: int) -> bool:
        """Permanently remove a task; returns False when it did not exist."""
        deleted = self._execute("delete", self.database.delete, self.TABLE, task_id)
        return bool(deleted)

    def _execute(self, operation: str, call: Callable[..., Any], *args: Any) -> Any:
        """Run a database call, translating client failures into DatabaseError."""
        try:
            return call(*args)
        except (ConnectionError, TimeoutError, OSError) as error:
            raise DatabaseError(
                "{0} failed on table {1}: {2}".format(operation, self.TABLE, error)
            ) from error
