"""Task model: data, validation rules and lifecycle.

The model owns every rule that depends only on a single task: title and
description limits, the due-date rule, the status machine, overdue detection
and priority comparison. Anything that needs the repository or the
notification gateway lives in :mod:`src.task_service` instead.

Timestamps go through :func:`current_time` rather than calling
``datetime.now()`` directly, so a test can replace the clock instead of
waiting for real time to pass.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional

TITLE_MIN_LENGTH = 3
TITLE_MAX_LENGTH = 100
DESCRIPTION_MAX_LENGTH = 500


def current_time() -> datetime:
    """Return the current local time.

    Single source of "now" for the whole model.
    """
    return datetime.now()


class ValidationError(ValueError):
    """Raised when task data breaks a validation rule."""


class InvalidTransitionError(ValueError):
    """Raised when a status change does not follow the task lifecycle."""


class TaskStatus(Enum):
    """The four states a task can be in."""

    TODO = "TODO"
    IN_PROGRESS = "IN_PROGRESS"
    DONE = "DONE"
    ARCHIVED = "ARCHIVED"


class TaskPriority(Enum):
    """Priority levels, ordered by their numeric value."""

    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4


# Forward moves only. ARCHIVED is reachable from anywhere and is terminal, so
# it is handled in can_transition() instead of being repeated in every row.
FORWARD_TRANSITIONS = {
    TaskStatus.TODO: (TaskStatus.IN_PROGRESS,),
    TaskStatus.IN_PROGRESS: (TaskStatus.DONE,),
    TaskStatus.DONE: (),
}


class Task:
    """A single task with validation and lifecycle rules.

    The eight attributes are the ones the system specification lists, which is
    one more than pylint's default taste for a data holder.
    """

    # pylint: disable=too-many-instance-attributes

    def __init__(
        self,
        title: str,
        description: str = "",
        priority: TaskPriority = TaskPriority.LOW,
        due_date: Optional[datetime] = None,
    ) -> None:
        """Create a task in the TODO state after validating its data."""
        self.validate_title(title)
        self.validate_description(description)
        self.validate_priority(priority)
        if due_date is not None:
            self.validate_due_date(due_date)

        now = current_time()
        self.task_id: Optional[int] = None
        self.title = title.strip()
        self.description = description or ""
        self.status = TaskStatus.TODO
        self.priority = priority
        self.due_date = due_date
        self.created_at = now
        self.updated_at = now

    def __repr__(self) -> str:
        """Return a short representation useful in test failure output."""
        return f"Task(title={self.title!r}, status={self.status.value}, priority={self.priority.name})"

    @staticmethod
    def validate_title(title: Any) -> None:
        """Check the title against the 3-100 character rule.

        Raises:
            ValidationError: when the title is missing or out of range.
        """
        if not isinstance(title, str) or not title.strip():
            raise ValidationError("Title is required")
        length = len(title.strip())
        if length < TITLE_MIN_LENGTH:
            raise ValidationError("Title must be at least 3 characters")
        if length > TITLE_MAX_LENGTH:
            raise ValidationError("Title must not exceed 100 characters")

    @staticmethod
    def validate_description(description: Any) -> None:
        """Check the optional description against the 500 character limit.

        Raises:
            ValidationError: when the description is not text or too long.
        """
        if description is None or description == "":
            return
        if not isinstance(description, str):
            raise ValidationError("Description must be text")
        if len(description) > DESCRIPTION_MAX_LENGTH:
            raise ValidationError("Description must not exceed 500 characters")

    @staticmethod
    def validate_priority(priority: Any) -> None:
        """Check that the priority is one of the four levels.

        Raises:
            ValidationError: when the priority is not a TaskPriority.
        """
        if not isinstance(priority, TaskPriority):
            raise ValidationError("Priority must be a TaskPriority")

    @staticmethod
    def validate_due_date(due_date: Any) -> None:
        """Check that the due date is a future datetime.

        Raises:
            ValidationError: when the due date is not a datetime or is past.
        """
        if not isinstance(due_date, datetime):
            raise ValidationError("Due date must be a datetime")
        if due_date < current_time():
            raise ValidationError("Due date must be in the future")

    def can_transition(self, new_status: TaskStatus) -> bool:
        """Return whether the task may move to ``new_status`` right now."""
        if self.status is TaskStatus.ARCHIVED:
            return False
        if new_status is TaskStatus.ARCHIVED:
            return True
        return new_status in FORWARD_TRANSITIONS.get(self.status, ())

    def transition_to(self, new_status: TaskStatus) -> "Task":
        """Move the task to ``new_status`` and refresh ``updated_at``.

        Raises:
            ValidationError: when ``new_status`` is not a TaskStatus.
            InvalidTransitionError: when the move is not allowed.
        """
        if not isinstance(new_status, TaskStatus):
            raise ValidationError("Status must be a TaskStatus")
        if not self.can_transition(new_status):
            raise InvalidTransitionError(
                f"Invalid transition from {self.status.value} to {new_status.value}"
            )
        self.status = new_status
        self.touch()
        return self

    def is_overdue(self) -> bool:
        """Return whether the task is past its due date and still open."""
        if self.status in (TaskStatus.DONE, TaskStatus.ARCHIVED):
            return False
        if self.due_date is None:
            return False
        return current_time() > self.due_date

    def compare_priority(self, other: "Task") -> int:
        """Compare priorities: 1 if higher than ``other``, -1 if lower, 0 if equal."""
        if self.priority.value > other.priority.value:
            return 1
        if self.priority.value < other.priority.value:
            return -1
        return 0

    def matches_title(self, term: str) -> bool:
        """Return whether ``term`` appears in the title, ignoring case."""
        if not term:
            return True
        return term.strip().lower() in self.title.lower()

    def touch(self) -> None:
        """Set ``updated_at`` to the current time."""
        self.updated_at = current_time()

    def to_dict(self) -> Dict[str, Any]:
        """Return the task as a storable row of primitive values."""
        return {
            "task_id": self.task_id,
            "title": self.title,
            "description": self.description,
            "status": self.status.value,
            "priority": self.priority.value,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, row: Dict[str, Any]) -> "Task":
        """Rebuild a task from a stored row.

        The due-date rule is not re-applied here: a stored task that is
        already overdue has to load, otherwise the overdue report could never
        read its own data back.
        """
        task = cls(row["title"], row.get("description", ""), TaskPriority(row["priority"]))
        task.task_id = row.get("task_id")
        task.status = TaskStatus(row["status"])
        task.due_date = datetime.fromisoformat(row["due_date"]) if row.get("due_date") else None
        task.created_at = datetime.fromisoformat(row["created_at"])
        task.updated_at = datetime.fromisoformat(row["updated_at"])
        return task
