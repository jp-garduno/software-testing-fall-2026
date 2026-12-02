"""Integration tests for TaskService.

Two levels of integration appear here:

* the three ``...WithDoubles`` classes run the service against doubles for
  the repository and the notification gateway, one class per group of use
  cases. That is where interaction is checked: what was saved, what was
  announced, and in which order.
* ``TestServiceOverRealRepository`` runs the service against a real
  ``TaskRepository`` backed by the in-memory ``FakeDatabase``. Only the
  database client and the notification gateway are substituted, so the
  service, the repository and the model really work together, including the
  serialise and load round trip.
"""

from datetime import timedelta
from unittest.mock import Mock, call

import pytest

from src.task import InvalidTransitionError, Task, TaskPriority, TaskStatus, ValidationError
from src.task_service import DuplicateTaskError, TaskNotFoundError, TaskService


class TestTaskServiceWithDoubles:
    """The service against a repository double and a notification double."""

    def test_create_task_with_valid_data_saves_and_notifies(
        self, task_service, mock_repository, mock_notification_service
    ):
        """Creating a task checks the title, stores it and sends one email."""
        task = task_service.create_task(
            "Write tests", "Unit and integration tests", TaskPriority.HIGH
        )

        assert task.title == "Write tests"
        mock_repository.find_by_title.assert_called_once_with("Write tests")
        mock_repository.save.assert_called_once_with(task)
        mock_notification_service.send_email.assert_called_once()
        subject = mock_notification_service.send_email.call_args[0][1]
        assert subject == "New Task Created"
        mock_notification_service.send_sms.assert_not_called()

    def test_create_task_with_duplicate_title_raises_and_writes_nothing(
        self, task_service, mock_repository, mock_notification_service
    ):
        """A taken title stops the use case before any side effect."""
        mock_repository.find_by_title.return_value = Task("Existing task")

        with pytest.raises(DuplicateTaskError, match="already exists"):
            task_service.create_task("Existing task")

        mock_repository.save.assert_not_called()
        mock_notification_service.send_email.assert_not_called()

    def test_create_task_with_invalid_title_raises_before_saving(
        self, task_service, mock_repository, mock_notification_service
    ):
        """Model validation runs before the task reaches the repository."""
        with pytest.raises(ValidationError, match="at least 3 characters"):
            task_service.create_task("ab")

        mock_repository.save.assert_not_called()
        mock_notification_service.send_email.assert_not_called()

    def test_create_task_with_urgent_priority_also_sends_sms(
        self, task_service, mock_notification_service
    ):
        """URGENT is the only priority that also goes out by SMS."""
        task_service.create_task("Fix production outage", priority=TaskPriority.URGENT)

        mock_notification_service.send_email.assert_called_once()
        mock_notification_service.send_sms.assert_called_once()
        assert "Urgent task" in mock_notification_service.send_sms.call_args[0][1]

    def test_create_task_saves_before_notifying(
        self, mock_repository, mock_notification_service
    ):
        """The order matters: a notification must never precede the write."""
        recorder = Mock()
        recorder.attach_mock(mock_repository.save, "save")
        recorder.attach_mock(mock_notification_service.send_email, "send_email")
        service = TaskService(mock_repository, mock_notification_service)

        service.create_task("Order matters")

        assert [name for name, _, _ in recorder.mock_calls] == ["save", "send_email"]

    def test_update_task_status_with_valid_transition_saves_and_notifies(
        self, task_service, mock_repository, mock_notification_service, stored_task
    ):
        """A status change stores the task and reports both states."""
        updated = task_service.update_task_status(1, TaskStatus.IN_PROGRESS)

        assert updated.status is TaskStatus.IN_PROGRESS
        mock_repository.find_by_id.assert_called_once_with(1)
        mock_repository.save.assert_called_once_with(stored_task)
        body = mock_notification_service.send_email.call_args[0][2]
        assert "TODO" in body
        assert "IN_PROGRESS" in body

    def test_update_task_status_with_invalid_transition_raises_and_writes_nothing(
        self, task_service, mock_repository, mock_notification_service, stored_task
    ):
        """A backwards move is rejected and leaves no trace."""
        stored_task.status = TaskStatus.DONE

        with pytest.raises(InvalidTransitionError, match="Invalid transition"):
            task_service.update_task_status(1, TaskStatus.IN_PROGRESS)

        mock_repository.save.assert_not_called()
        mock_notification_service.send_email.assert_not_called()

    def test_update_task_status_with_unknown_id_raises_not_found(
        self, task_service, mock_repository
    ):
        """An id the repository does not know about is an error, not a no-op."""
        mock_repository.find_by_id.return_value = None

        with pytest.raises(TaskNotFoundError, match="Task 99 not found"):
            task_service.update_task_status(99, TaskStatus.IN_PROGRESS)

        mock_repository.save.assert_not_called()

    def test_complete_workflow_from_todo_to_done_sends_one_email_per_step(
        self, task_service, mock_repository, mock_notification_service, stored_task
    ):
        """The full lifecycle is two transitions, two saves and two emails."""
        task_service.update_task_status(1, TaskStatus.IN_PROGRESS)
        task_service.update_task_status(1, TaskStatus.DONE)

        assert stored_task.status is TaskStatus.DONE
        assert mock_repository.save.call_count == 2
        assert mock_notification_service.send_email.call_count == 2
        subjects = [args[0][1] for args in mock_notification_service.send_email.call_args_list]
        assert subjects == ["Task Status Updated", "Task Status Updated"]


class TestTaskRemovalWithDoubles:
    """Soft delete, permanent delete and the rules around an archived task."""

    def test_delete_task_marks_the_task_as_archived(
        self, task_service, mock_repository, stored_task
    ):
        """Deleting is a soft delete: the task is archived, not removed."""
        result = task_service.delete_task(1)

        assert result.status is TaskStatus.ARCHIVED
        mock_repository.save.assert_called_once_with(stored_task)
        mock_repository.delete.assert_not_called()

    @pytest.mark.usefixtures("stored_task")
    def test_delete_task_twice_raises_because_archived_is_terminal(self, task_service):
        """An archived task cannot be archived again, so it cannot be restored."""
        task_service.delete_task(1)

        with pytest.raises(InvalidTransitionError, match="Invalid transition from ARCHIVED"):
            task_service.delete_task(1)

    def test_archived_task_rejects_further_field_updates(self, task_service, stored_task):
        """Archiving freezes the task against every other change."""
        stored_task.status = TaskStatus.ARCHIVED

        with pytest.raises(InvalidTransitionError, match="archived task cannot be modified"):
            task_service.update_task(1, {"priority": TaskPriority.HIGH})

    @pytest.mark.usefixtures("stored_task")
    def test_purge_task_deletes_the_row_and_notifies(
        self, task_service, mock_repository, mock_notification_service
    ):
        """A permanent delete removes the row and announces it."""
        assert task_service.purge_task(1) is True

        mock_repository.delete.assert_called_once_with(1)
        assert mock_notification_service.send_email.call_args[0][1] == "Task Deleted"

    @pytest.mark.usefixtures("stored_task")
    def test_purge_task_when_the_row_is_already_gone_raises(
        self, task_service, mock_repository, mock_notification_service
    ):
        """A delete that removed nothing is reported, not silently accepted."""
        mock_repository.delete.return_value = False

        with pytest.raises(TaskNotFoundError, match="could not be deleted"):
            task_service.purge_task(1)

        mock_notification_service.send_email.assert_not_called()

    def test_update_task_with_new_values_validates_and_saves_once(
        self, task_service, mock_repository, stored_task, future_date
    ):
        """Every updatable field can change in a single call."""
        new_due = future_date + timedelta(days=1)

        updated = task_service.update_task(
            1,
            {
                "title": "Write better tests",
                "description": "with coverage",
                "priority": TaskPriority.URGENT,
                "due_date": new_due,
            },
        )

        assert updated.title == "Write better tests"
        assert updated.description == "with coverage"
        assert updated.priority is TaskPriority.URGENT
        assert updated.due_date == new_due
        mock_repository.save.assert_called_once_with(stored_task)

    @pytest.mark.usefixtures("stored_task")
    def test_update_task_with_a_title_another_task_owns_raises(
        self, task_service, mock_repository
    ):
        """The unique-title rule also applies to updates."""
        mock_repository.find_by_title.return_value = Task("Taken title")

        with pytest.raises(DuplicateTaskError, match="already exists"):
            task_service.update_task(1, {"title": "Taken title"})

        mock_repository.save.assert_not_called()

    def test_update_task_with_its_own_title_skips_the_uniqueness_check(
        self, task_service, mock_repository, stored_task
    ):
        """Re-sending the current title is not a duplicate."""
        task_service.update_task(1, {"title": stored_task.title})

        mock_repository.find_by_title.assert_not_called()
        mock_repository.save.assert_called_once()

    @pytest.mark.usefixtures("stored_task")
    def test_update_task_with_an_unknown_field_raises(self, task_service, mock_repository):
        """Only the four documented fields can be updated."""
        with pytest.raises(ValueError, match="Fields cannot be updated: status"):
            task_service.update_task(1, {"status": TaskStatus.DONE})

        mock_repository.save.assert_not_called()

    @pytest.mark.usefixtures("stored_task")
    def test_update_task_with_a_past_due_date_raises(
        self, task_service, mock_repository, past_date
    ):
        """The future-due-date rule is enforced on updates too."""
        with pytest.raises(ValidationError, match="must be in the future"):
            task_service.update_task(1, {"due_date": past_date})

        mock_repository.save.assert_not_called()


class TestOverdueSweepWithDoubles:
    """The periodic overdue check and the notifications it produces."""

    def test_check_overdue_tasks_notifies_only_the_overdue_ones(
        self, task_service, mock_repository, mock_notification_service, make_overdue_task, todo_task
    ):
        """The sweep reports late tasks and ignores the rest."""
        mock_repository.find_all.return_value = [make_overdue_task(), todo_task]

        overdue = task_service.check_overdue_tasks()

        assert [task.title for task in overdue] == ["Overdue task"]
        mock_notification_service.send_email.assert_called_once()
        assert "overdue" in mock_notification_service.send_email.call_args[0][2].lower()

    def test_check_overdue_tasks_sends_sms_for_urgent_overdue_tasks(
        self, task_service, mock_repository, mock_notification_service, make_overdue_task
    ):
        """An urgent task that is late is also escalated by SMS."""
        mock_repository.find_all.return_value = [
            make_overdue_task("Ship the hotfix", TaskPriority.URGENT)
        ]

        task_service.check_overdue_tasks()

        mock_notification_service.send_sms.assert_called_once()

    def test_check_overdue_tasks_with_nothing_late_sends_no_notification(
        self, task_service, mock_repository, mock_notification_service, todo_task
    ):
        """No late task means no noise."""
        mock_repository.find_all.return_value = [todo_task]

        assert task_service.check_overdue_tasks() == []
        mock_notification_service.send_email.assert_not_called()


class TestServiceOverRealRepository:
    """The service, the real repository and the model working together."""

    @pytest.fixture
    def service(self, repository, mock_notification_service) -> TaskService:
        """Service wired to a real repository over the in-memory database."""
        return TaskService(repository, mock_notification_service)

    def test_create_task_stores_a_row_that_can_be_read_back(
        self, service, repository, fake_database, future_date
    ):
        """A created task is one database row and loads back identically."""
        created = service.create_task("Plan the sprint", "scope it", TaskPriority.HIGH, future_date)

        assert created.task_id == 1
        assert len(fake_database.rows) == 1
        reloaded = repository.find_by_id(1)
        assert reloaded.title == "Plan the sprint"
        assert reloaded.priority is TaskPriority.HIGH
        assert reloaded.due_date == future_date

    def test_create_task_twice_with_the_same_title_is_rejected_by_the_database_lookup(
        self, service
    ):
        """The uniqueness rule works against real stored rows."""
        service.create_task("Plan the sprint")

        with pytest.raises(DuplicateTaskError, match="already exists"):
            service.create_task("Plan the sprint")

    def test_status_change_is_persisted_across_a_reload(self, service, repository):
        """The transition reaches the database, not just the in-memory object."""
        created = service.create_task("Plan the sprint")

        service.update_task_status(created.task_id, TaskStatus.IN_PROGRESS)

        assert repository.find_by_id(created.task_id).status is TaskStatus.IN_PROGRESS

    def test_complete_workflow_create_start_finish_archive_persists_each_step(
        self, service, repository
    ):
        """Four use cases in a row leave the stored task archived."""
        created = service.create_task("Walk the lifecycle")
        task_id = created.task_id

        service.update_task_status(task_id, TaskStatus.IN_PROGRESS)
        service.update_task_status(task_id, TaskStatus.DONE)
        service.delete_task(task_id)

        stored = repository.find_by_id(task_id)
        assert stored.status is TaskStatus.ARCHIVED
        assert stored.updated_at >= stored.created_at

    def test_purge_task_removes_the_row_for_good(self, service, repository, fake_database):
        """After a purge the row is gone from the database."""
        created = service.create_task("Temporary task")

        service.purge_task(created.task_id)

        assert fake_database.rows == {}
        assert repository.find_by_id(created.task_id) is None

    @pytest.mark.usefixtures("seeded_repository")
    def test_search_tasks_by_status_returns_only_that_status(self, service):
        """A status filter narrows the result to one task."""
        results = service.search_tasks(status=TaskStatus.IN_PROGRESS)

        assert [task.title for task in results] == ["Review the pull request"]

    @pytest.mark.usefixtures("seeded_repository")
    def test_filter_tasks_by_priority_returns_only_that_priority(self, service):
        """A priority filter narrows the result to one task."""
        results = service.search_tasks(priority=TaskPriority.URGENT)

        assert [task.title for task in results] == ["Ship the release"]

    @pytest.mark.usefixtures("seeded_repository")
    def test_search_tasks_by_partial_title_is_case_insensitive(self, service):
        """A fragment of the title is enough to find a task."""
        results = service.search_tasks(title="SPRINT")

        assert [task.title for task in results] == ["Plan the sprint"]

    @pytest.mark.usefixtures("seeded_repository")
    def test_search_tasks_combining_filters_requires_every_condition(self, service):
        """Filters are combined with AND, so one mismatch excludes the task."""
        assert service.search_tasks(status=TaskStatus.TODO, priority=TaskPriority.HIGH)
        assert service.search_tasks(status=TaskStatus.TODO, priority=TaskPriority.URGENT) == []

    @pytest.mark.usefixtures("seeded_repository")
    def test_search_tasks_without_filters_returns_everything(self, service):
        """No filter is not a filter."""
        assert len(service.search_tasks()) == 3

    @pytest.mark.usefixtures("seeded_repository")
    def test_list_by_priority_sorts_from_urgent_down_to_low(self, service):
        """Sorting follows URGENT > HIGH > MEDIUM > LOW."""
        titles = [task.title for task in service.list_by_priority()]

        assert titles == ["Ship the release", "Plan the sprint", "Review the pull request"]

    def test_check_overdue_tasks_reads_stored_rows(
        self, service, repository, mock_notification_service, make_overdue_task
    ):
        """The sweep works on tasks loaded from the database."""
        repository.save(make_overdue_task("Late report"))

        overdue = service.check_overdue_tasks()

        assert [task.title for task in overdue] == ["Late report"]
        assert mock_notification_service.send_email.call_args_list == [
            call("user@example.com", "Task Overdue", "Task 'Late report' is overdue!")
        ]
