"""Test doubles, interaction verification and failure injection.

The three kinds of double this homework asks for are each used where they fit:

* **stub** - ``find_by_title.return_value = None`` feeds the code under test a
  canned answer so a path can be reached;
* **mock** - ``send_email.assert_called_once_with(...)`` checks that the right
  collaborator was called with the right arguments;
* **fake** - :class:`FakeTaskRepository` is a small working implementation,
  used where a whole workflow has to run and canned answers would turn the
  test into a transcript of the production code.

The last class injects failures that are impossible to trigger on demand with
a real database or a real mail server.
"""

from datetime import timedelta
from typing import Dict, List, Optional
from unittest.mock import ANY, Mock, call, patch

import pytest

from src.notification_service import NotificationError, NotificationService
from src.task import Task, TaskPriority, TaskStatus
from src.task_repository import DatabaseError
from src.task_service import DuplicateTaskError, TaskService


class FakeTaskRepository:
    """A working in-memory repository, used as a fake in whole workflows."""

    def __init__(self) -> None:
        """Start empty."""
        self.tasks: Dict[int, Task] = {}
        self.next_id = 1

    def save(self, task: Task) -> Task:
        """Store the task, assigning an id the first time."""
        if task.task_id is None:
            task.task_id = self.next_id
            self.next_id += 1
        self.tasks[task.task_id] = task
        return task

    def find_by_id(self, task_id: int) -> Optional[Task]:
        """Return the stored task with that id, if any."""
        return self.tasks.get(task_id)

    def find_by_title(self, title: str) -> Optional[Task]:
        """Return the stored task with that exact title, if any."""
        for task in self.tasks.values():
            if task.title == title:
                return task
        return None

    def find_all(self) -> List[Task]:
        """Return every stored task."""
        return list(self.tasks.values())

    def delete(self, task_id: int) -> bool:
        """Remove a task, reporting whether it was there."""
        return self.tasks.pop(task_id, None) is not None


class TestStubsFeedThePathsUnderTest:
    """Stubs: canned return values that steer the code under test."""

    def test_a_stubbed_empty_lookup_lets_creation_through(
        self, task_service, mock_repository
    ):
        """find_by_title answering None is what makes the title free."""
        mock_repository.find_by_title.return_value = None

        task = task_service.create_task("Stubbed as free")

        assert task.status is TaskStatus.TODO

    def test_a_stubbed_existing_task_blocks_creation(self, task_service, mock_repository):
        """The same stub with a task in it reaches the duplicate branch."""
        mock_repository.find_by_title.return_value = Task("Stubbed as taken")

        with pytest.raises(DuplicateTaskError):
            task_service.create_task("Stubbed as taken")

    def test_a_stubbed_task_list_drives_the_overdue_sweep(
        self, task_service, mock_repository, make_overdue_task
    ):
        """find_all answering a fixed list makes the sweep deterministic."""
        mock_repository.find_all.return_value = [
            make_overdue_task("First late task"),
            make_overdue_task("Second late task"),
        ]

        assert len(task_service.check_overdue_tasks()) == 2


class TestMocksVerifyInteractions:
    """Mocks: what was called, with which arguments, how many times."""

    def test_create_task_sends_exactly_one_email_to_the_configured_recipient(
        self, mock_repository, mock_notification_service
    ):
        """The recipient comes from the service configuration, not the task."""
        service = TaskService(
            mock_repository, mock_notification_service, recipient="emmanuel@example.com"
        )

        service.create_task("Verify the recipient")

        mock_notification_service.send_email.assert_called_once_with(
            "emmanuel@example.com", "New Task Created", ANY
        )

    def test_create_task_passes_the_task_itself_to_the_repository(
        self, task_service, mock_repository
    ):
        """The repository receives the task object, not a copy or a row."""
        task = task_service.create_task("Verify the argument")

        assert mock_repository.save.call_args == call(task)

    def test_create_urgent_task_calls_its_collaborators_in_order(
        self, mock_repository, mock_notification_service
    ):
        """Save, then email, then SMS: no notification before the write."""
        recorder = Mock()
        recorder.attach_mock(mock_repository.save, "save")
        recorder.attach_mock(mock_notification_service.send_email, "send_email")
        recorder.attach_mock(mock_notification_service.send_sms, "send_sms")
        service = TaskService(mock_repository, mock_notification_service)

        service.create_task("Fix the outage", priority=TaskPriority.URGENT)

        assert [name for name, _, _ in recorder.mock_calls] == [
            "save",
            "send_email",
            "send_sms",
        ]

    def test_a_read_only_use_case_never_writes(self, task_service, mock_repository):
        """Searching must not save, delete or look anything up by id."""
        task_service.search_tasks(status=TaskStatus.TODO)

        mock_repository.find_all.assert_called_once_with()
        mock_repository.save.assert_not_called()
        mock_repository.delete.assert_not_called()
        mock_repository.find_by_id.assert_not_called()

    def test_the_repository_double_rejects_methods_the_real_class_lacks(
        self, mock_repository
    ):
        """Mock(spec=TaskRepository) keeps the double honest about its interface."""
        with pytest.raises(AttributeError):
            mock_repository.find_by_tag("urgent")

    def test_the_notification_double_rejects_methods_the_real_class_lacks(
        self, mock_notification_service
    ):
        """The same guard applies to the notification gateway."""
        with pytest.raises(AttributeError):
            mock_notification_service.send_push("hello")


class TestFakeRepositoryRunsWholeWorkflows:
    """A fake where canned answers would hide the behaviour under test."""

    @pytest.fixture
    def fake_repository(self) -> FakeTaskRepository:
        """An empty in-memory repository."""
        return FakeTaskRepository()

    @pytest.fixture
    def service(self, fake_repository, mock_notification_service) -> TaskService:
        """Service over the fake repository and the notification double."""
        return TaskService(fake_repository, mock_notification_service)

    def test_the_fake_enforces_unique_titles_across_two_calls(self, service):
        """The duplicate rule holds without any lookup being stubbed."""
        service.create_task("Only once")

        with pytest.raises(DuplicateTaskError, match="already exists"):
            service.create_task("Only once")

    def test_a_task_can_be_created_started_finished_and_archived(
        self, service, fake_repository, mock_notification_service
    ):
        """One task walks the whole lifecycle through the public use cases."""
        task = service.create_task("Walk the lifecycle")

        service.update_task_status(task.task_id, TaskStatus.IN_PROGRESS)
        service.update_task_status(task.task_id, TaskStatus.DONE)
        service.delete_task(task.task_id)

        assert fake_repository.find_by_id(task.task_id).status is TaskStatus.ARCHIVED
        assert mock_notification_service.send_email.call_count == 4

    def test_a_renamed_task_frees_its_old_title(self, service):
        """After a rename the previous title can be used again."""
        task = service.create_task("Old name")

        service.update_task(task.task_id, {"title": "New name"})
        reused = service.create_task("Old name")

        assert reused.task_id != task.task_id

    def test_search_and_sort_work_against_the_fake(self, service, future_date):
        """Filtering and sorting read whatever the fake currently holds."""
        service.create_task("Chase the invoice", priority=TaskPriority.LOW)
        service.create_task("Fix the outage", priority=TaskPriority.URGENT)
        service.create_task("Write the report", priority=TaskPriority.MEDIUM, due_date=future_date)

        assert [task.title for task in service.list_by_priority()][0] == "Fix the outage"
        assert len(service.search_tasks(priority=TaskPriority.LOW)) == 1
        assert len(service.search_tasks(due_between=(None, future_date))) == 1

    def test_a_purged_task_is_gone_from_the_fake(self, service, fake_repository):
        """The permanent delete really removes the task."""
        task = service.create_task("Temporary task")

        service.purge_task(task.task_id)

        assert fake_repository.find_all() == []


class TestInjectedFailures:
    """Failures that a real database or mail server would not produce on demand."""

    def test_repository_failure_on_save_stops_the_use_case(
        self, task_service, mock_repository, mock_notification_service
    ):
        """A write that failed must not be announced as a success."""
        mock_repository.save.side_effect = DatabaseError("insert failed on table tasks")

        with pytest.raises(DatabaseError, match="insert failed"):
            task_service.create_task("Doomed task")

        mock_notification_service.send_email.assert_not_called()

    def test_repository_failure_on_the_duplicate_lookup_stops_the_use_case(
        self, task_service, mock_repository
    ):
        """The first read is as fallible as the write."""
        mock_repository.find_by_title.side_effect = DatabaseError("find_by_title failed")

        with pytest.raises(DatabaseError):
            task_service.create_task("Doomed task")

        mock_repository.save.assert_not_called()

    @pytest.mark.usefixtures("stored_task")
    def test_repository_failure_during_a_status_change_leaves_no_notification(
        self, task_service, mock_repository, mock_notification_service
    ):
        """The status change is announced only once it is stored."""
        mock_repository.save.side_effect = DatabaseError("update failed on table tasks")

        with pytest.raises(DatabaseError):
            task_service.update_task_status(1, TaskStatus.IN_PROGRESS)

        mock_notification_service.send_email.assert_not_called()

    def test_notification_failure_does_not_break_task_creation(
        self, task_service, mock_repository, mock_notification_service
    ):
        """A mail server outage cannot undo a task that was saved."""
        mock_notification_service.send_email.side_effect = NotificationError(
            "email delivery failed after 3 attempts"
        )

        task = task_service.create_task("Created anyway")

        assert task.title == "Created anyway"
        mock_repository.save.assert_called_once()
        mock_notification_service.send_email.assert_called_once()

    @pytest.mark.usefixtures("stored_task")
    def test_notification_failure_does_not_break_a_status_change(
        self, task_service, mock_repository, mock_notification_service
    ):
        """The same holds for every other use case that notifies."""
        mock_notification_service.send_email.side_effect = NotificationError("gateway down")

        updated = task_service.update_task_status(1, TaskStatus.IN_PROGRESS)

        assert updated.status is TaskStatus.IN_PROGRESS
        mock_repository.save.assert_called_once()

    def test_sms_failure_does_not_break_an_urgent_task(
        self, task_service, mock_notification_service
    ):
        """The SMS escalation is best effort, like the email."""
        mock_notification_service.send_sms.side_effect = NotificationError("sms gateway down")

        task = task_service.create_task("Fix the outage", priority=TaskPriority.URGENT)

        assert task.priority is TaskPriority.URGENT
        mock_notification_service.send_sms.assert_called_once()

    def test_an_overdue_sweep_keeps_going_after_a_failed_notification(
        self, task_service, mock_repository, mock_notification_service, make_overdue_task
    ):
        """One undelivered email must not hide the rest of the late tasks."""
        mock_repository.find_all.return_value = [
            make_overdue_task("First late task"),
            make_overdue_task("Second late task"),
        ]
        mock_notification_service.send_email.side_effect = [
            NotificationError("gateway down"),
            True,
        ]

        overdue = task_service.check_overdue_tasks()

        assert len(overdue) == 2
        assert mock_notification_service.send_email.call_count == 2

    def test_a_gateway_failure_reaches_the_service_as_a_notification_error(
        self, mock_repository
    ):
        """The real gateway, with a failing client, is what the service survives."""
        email_client = Mock()
        email_client.send.side_effect = ConnectionError("connection refused")
        notifications = NotificationService(email_client, Mock(), max_attempts=2, sleep=Mock())
        service = TaskService(mock_repository, notifications)

        task = service.create_task("Created anyway")

        assert task.task_id == 1
        assert email_client.send.call_count == 2


class TestPatchingTheClock:
    """Time is an external dependency too, so it is patched, never waited for."""

    def test_a_task_becomes_overdue_once_the_clock_moves_past_its_due_date(
        self, task_service, mock_repository, future_date
    ):
        """Moving the clock is enough: no attribute is rewritten by hand."""
        task = Task("Submit the homework", "", TaskPriority.HIGH, future_date)
        mock_repository.find_all.return_value = [task]

        assert task_service.check_overdue_tasks() == []

        with patch("src.task.current_time", return_value=future_date + timedelta(hours=1)):
            overdue = task_service.check_overdue_tasks()

        assert overdue == [task]

    def test_a_due_date_that_is_future_only_in_the_patched_present_is_accepted(
        self, task_service, past_date
    ):
        """Validation reads the same clock, so it can be moved backwards too."""
        with patch("src.task.current_time", return_value=past_date - timedelta(days=1)):
            task = task_service.create_task("Back dated task", due_date=past_date)

        assert task.due_date == past_date

    def test_the_retry_loop_never_sleeps_for_real(self):
        """The injected sleep is what keeps the suite under a second."""
        email_client = Mock()
        email_client.send.side_effect = [TimeoutError("timed out"), None]
        sleep = Mock()

        NotificationService(email_client, Mock(), sleep=sleep).send_email(
            "user@example.com", "Subject", "Body"
        )

        sleep.assert_called_once()
        assert sleep.call_args[0][0] < 1
