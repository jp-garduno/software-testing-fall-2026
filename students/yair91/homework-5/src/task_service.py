"""Business logic layer: orchestrates the repository and the notifications.

Everything that needs more than one task, or more than one collaborator,
lives here: the unique-title rule, the "archived tasks are frozen" rule, the
overdue sweep, search and sorting. The service never touches a database or a
mail server itself, it only calls the two collaborators it was given, which
is what makes it testable with doubles.

Order matters in every write: persist first, notify second. A notification
that fails must not undo a task that was saved, and a task that was not saved
must never produce a notification.
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from src.notification_service import NotificationError
from src.task import InvalidTransitionError, Task, TaskPriority, TaskStatus

LOGGER = logging.getLogger(__name__)

DEFAULT_RECIPIENT = "user@example.com"
DEFAULT_SMS_NUMBER = "+15550100100"
UPDATABLE_FIELDS = ("title", "description", "priority", "due_date")


class TaskNotFoundError(ValueError):
    """Raised when no task exists for the requested id."""


class DuplicateTaskError(ValueError):
    """Raised when a title is already taken by another task."""


class TaskService:
    """Task management use cases."""

    def __init__(
        self,
        repository: Any,
        notification_service: Any,
        recipient: str = DEFAULT_RECIPIENT,
        sms_number: str = DEFAULT_SMS_NUMBER,
    ) -> None:
        """Store the collaborators and the addresses notifications go to."""
        self.repository = repository
        self.notification_service = notification_service
        self.recipient = recipient
        self.sms_number = sms_number

    def create_task(
        self,
        title: str,
        description: str = "",
        priority: TaskPriority = TaskPriority.LOW,
        due_date: Optional[datetime] = None,
    ) -> Task:
        """Create a task, store it and announce it.

        Raises:
            DuplicateTaskError: when the title already exists.
            ValidationError: when the data breaks a model rule.
        """
        if self.repository.find_by_title(title) is not None:
            raise DuplicateTaskError("Task with title '{0}' already exists".format(title))

        task = Task(title, description, priority, due_date)
        self.repository.save(task)

        self._notify_email(
            "New Task Created", "Task '{0}' has been created".format(task.title)
        )
        if task.priority is TaskPriority.URGENT:
            self._notify_sms("Urgent task '{0}' has been created".format(task.title))
        return task

    def update_task(self, task_id: int, changes: Dict[str, Any]) -> Task:
        """Apply field changes to a task and store it.

        Only ``title``, ``description``, ``priority`` and ``due_date`` can be
        changed, and an archived task cannot be changed at all.

        Raises:
            TaskNotFoundError: when the id is unknown.
            InvalidTransitionError: when the task is archived.
            DuplicateTaskError: when the new title is already taken.
            ValidationError: when a new value breaks a model rule.
        """
        task = self._require_task(task_id)
        if task.status is TaskStatus.ARCHIVED:
            raise InvalidTransitionError("An archived task cannot be modified")

        unknown = [field for field in changes if field not in UPDATABLE_FIELDS]
        if unknown:
            raise ValueError("Fields cannot be updated: {0}".format(", ".join(sorted(unknown))))

        if "title" in changes:
            self._apply_title(task, changes["title"])
        if "description" in changes:
            Task.validate_description(changes["description"])
            task.description = changes["description"] or ""
        if "priority" in changes:
            Task.validate_priority(changes["priority"])
            task.priority = changes["priority"]
        if "due_date" in changes:
            Task.validate_due_date(changes["due_date"])
            task.due_date = changes["due_date"]

        task.touch()
        self.repository.save(task)
        return task

    def update_task_status(self, task_id: int, new_status: TaskStatus) -> Task:
        """Move a task to a new status, store it and announce the change.

        Raises:
            TaskNotFoundError: when the id is unknown.
            InvalidTransitionError: when the move is not allowed.
        """
        task = self._require_task(task_id)
        old_status = task.status

        task.transition_to(new_status)
        self.repository.save(task)

        self._notify_email(
            "Task Status Updated",
            "Task '{0}' changed from {1} to {2}".format(
                task.title, old_status.value, new_status.value
            ),
        )
        return task

    def delete_task(self, task_id: int) -> Task:
        """Soft delete a task by archiving it.

        Raises:
            TaskNotFoundError: when the id is unknown.
            InvalidTransitionError: when the task is already archived.
        """
        return self.update_task_status(task_id, TaskStatus.ARCHIVED)

    def purge_task(self, task_id: int) -> bool:
        """Permanently delete a task. The task cannot be recovered afterwards.

        Raises:
            TaskNotFoundError: when the id is unknown or the row was gone.
        """
        task = self._require_task(task_id)
        if not self.repository.delete(task_id):
            raise TaskNotFoundError("Task {0} could not be deleted".format(task_id))

        self._notify_email(
            "Task Deleted", "Task '{0}' was permanently deleted".format(task.title)
        )
        return True

    def check_overdue_tasks(self) -> List[Task]:
        """Notify about every open task past its due date and return them."""
        overdue = [task for task in self.repository.find_all() if task.is_overdue()]
        for task in overdue:
            self._notify_email(
                "Task Overdue", "Task '{0}' is overdue!".format(task.title)
            )
            if task.priority is TaskPriority.URGENT:
                self._notify_sms("Urgent task '{0}' is overdue".format(task.title))
        return overdue

    def search_tasks(
        self,
        status: Optional[TaskStatus] = None,
        priority: Optional[TaskPriority] = None,
        title: Optional[str] = None,
        due_between: Optional[Tuple[Optional[datetime], Optional[datetime]]] = None,
    ) -> List[Task]:
        """Return the tasks matching every filter given.

        ``due_between`` is an inclusive ``(after, before)`` pair; either end
        may be None to leave that side open. A task without a due date never
        matches a date filter.
        """
        after, before = due_between if due_between else (None, None)
        matches = []
        for task in self.repository.find_all():
            if status is not None and task.status is not status:
                continue
            if priority is not None and task.priority is not priority:
                continue
            if title and not task.matches_title(title):
                continue
            if (after is not None or before is not None) and task.due_date is None:
                continue
            if after is not None and task.due_date < after:
                continue
            if before is not None and task.due_date > before:
                continue
            matches.append(task)
        return matches

    def list_by_priority(self) -> List[Task]:
        """Return every task sorted from URGENT down to LOW."""
        return sorted(
            self.repository.find_all(), key=lambda task: task.priority.value, reverse=True
        )

    def _apply_title(self, task: Task, title: Any) -> None:
        """Validate and set a new title, keeping titles unique."""
        Task.validate_title(title)
        new_title = title.strip()
        if new_title == task.title:
            return
        if self.repository.find_by_title(new_title) is not None:
            raise DuplicateTaskError("Task with title '{0}' already exists".format(new_title))
        task.title = new_title

    def _require_task(self, task_id: int) -> Task:
        """Return the task with that id or raise TaskNotFoundError."""
        task = self.repository.find_by_id(task_id)
        if task is None:
            raise TaskNotFoundError("Task {0} not found".format(task_id))
        return task

    def _notify_email(self, subject: str, body: str) -> bool:
        """Send an email notification, logging instead of failing the use case."""
        try:
            self.notification_service.send_email(self.recipient, subject, body)
            return True
        except NotificationError as error:
            LOGGER.warning("email notification '%s' was not delivered: %s", subject, error)
            return False

    def _notify_sms(self, message: str) -> bool:
        """Send an SMS notification, logging instead of failing the use case."""
        try:
            self.notification_service.send_sms(self.sms_number, message)
            return True
        except NotificationError as error:
            LOGGER.warning("sms notification was not delivered: %s", error)
            return False
