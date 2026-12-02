"""Tests written to close the branches the first two suites left open.

After the model, integration and mocking suites were in place the coverage
report still showed gaps in three places: the repository's error translation,
the retry loop in the notification gateway, and the date side of
``search_tasks``. Each class below targets one of those, and
``reports/coverage-analysis.md`` records which line each one closed.
"""

import time
from datetime import timedelta
from unittest.mock import Mock, call

import pytest

from src.notification_service import (
    RETRY_DELAY_SECONDS,
    NotificationError,
    NotificationService,
)
from src.task import Task, TaskPriority, TaskStatus
from src.task_repository import DatabaseError, TaskRepository


class TestRepositoryPersistence:
    """The repository against the in-memory database client."""

    def test_save_without_id_inserts_and_assigns_the_new_id(self, repository, fake_database):
        """An unsaved task is inserted and takes the id the database gives it."""
        task = Task("Write the migration")

        repository.save(task)

        assert task.task_id == 1
        assert fake_database.rows[1]["title"] == "Write the migration"

    def test_save_with_id_updates_the_existing_row(self, repository, fake_database):
        """A saved task is updated in place, it does not become a second row."""
        task = Task("Write the migration")
        repository.save(task)

        task.priority = TaskPriority.URGENT
        repository.save(task)

        assert len(fake_database.rows) == 1
        assert fake_database.rows[1]["priority"] == TaskPriority.URGENT.value

    def test_find_by_id_with_a_stored_task_returns_it(self, seeded_repository):
        """A stored row loads back as a task."""
        assert seeded_repository.find_by_id(1).title == "Plan the sprint"

    def test_find_by_id_with_an_unknown_id_returns_none(self, seeded_repository):
        """A missing row is None, not an error."""
        assert seeded_repository.find_by_id(404) is None

    def test_find_by_title_with_an_exact_match_returns_the_task(self, seeded_repository):
        """The title lookup matches the whole title."""
        assert seeded_repository.find_by_title("Ship the release").task_id == 3

    def test_find_by_title_with_a_partial_title_returns_none(self, seeded_repository):
        """The lookup behind the uniqueness rule is exact, not partial."""
        assert seeded_repository.find_by_title("Ship") is None

    def test_find_all_on_an_empty_database_returns_an_empty_list(self, repository):
        """Nothing stored means an empty list, not None."""
        assert repository.find_all() == []

    def test_find_all_returns_every_stored_task(self, seeded_repository):
        """Each stored row comes back as a task in its stored state."""
        tasks = seeded_repository.find_all()

        assert len(tasks) == 3
        assert {task.status for task in tasks} == {
            TaskStatus.TODO,
            TaskStatus.IN_PROGRESS,
            TaskStatus.DONE,
        }

    def test_find_all_tolerates_a_client_that_returns_nothing(self):
        """A driver that answers None for an empty table is handled."""
        database = Mock()
        database.select_all.return_value = None

        assert TaskRepository(database).find_all() == []

    def test_delete_with_a_stored_id_returns_true(self, seeded_repository, fake_database):
        """Deleting a stored row reports success and removes it."""
        assert seeded_repository.delete(1) is True
        assert 1 not in fake_database.rows

    def test_delete_with_an_unknown_id_returns_false(self, seeded_repository):
        """Deleting nothing reports failure instead of pretending."""
        assert seeded_repository.delete(404) is False

    @pytest.mark.parametrize(
        "broken_call, reported_as",
        [
            ("insert", "insert"),
            ("update", "update"),
            ("select_one", "find_by_id"),
            ("select_all", "find_all"),
            ("delete", "delete"),
        ],
    )
    def test_every_operation_translates_a_transport_failure(
        self, make_database, future_date, broken_call, reported_as
    ):
        """Whatever the driver raises, callers only ever see DatabaseError."""
        repository = TaskRepository(make_database(fail_on=broken_call))
        stored = Task("Already saved", "", TaskPriority.LOW, future_date)
        stored.task_id = 1
        use_cases = {
            "insert": lambda: repository.save(Task("Brand new")),
            "update": lambda: repository.save(stored),
            "select_one": lambda: repository.find_by_id(1),
            "select_all": repository.find_all,
            "delete": lambda: repository.delete(1),
        }

        with pytest.raises(DatabaseError, match=f"{reported_as} failed on table tasks"):
            use_cases[broken_call]()

    def test_database_error_keeps_the_original_failure_as_its_cause(self, repository):
        """The driver's exception is chained, so the log still shows the root cause."""
        repository.database.fail_on = "insert"

        with pytest.raises(DatabaseError) as failure:
            repository.save(Task("Brand new"))

        assert isinstance(failure.value.__cause__, ConnectionError)

    def test_an_unknown_table_is_not_swallowed_as_a_database_error(self, repository):
        """Only transport failures are translated; a bug is left to surface."""
        repository.TABLE = "not_tasks"

        with pytest.raises(ValueError, match="unknown table"):
            repository.find_all()


class TestNotificationRetries:
    """The retry loop in the notification gateway."""

    @pytest.fixture
    def clients(self):
        """A pair of gateway doubles that succeed by default."""
        return Mock(name="email_client"), Mock(name="sms_client")

    @pytest.fixture
    def sleep(self):
        """A stand-in for time.sleep, so retries cost no real time."""
        return Mock(name="sleep")

    def test_send_email_that_succeeds_first_time_does_not_retry(self, clients, sleep):
        """One successful call is one call to the gateway and no waiting."""
        email_client, sms_client = clients
        service = NotificationService(email_client, sms_client, sleep=sleep)

        assert service.send_email("user@example.com", "Subject", "Body") is True
        email_client.send.assert_called_once_with("user@example.com", "Subject", "Body")
        sleep.assert_not_called()

    def test_send_email_retries_after_a_transport_failure_and_succeeds(self, clients, sleep):
        """A gateway that fails once is retried, and the caller sees success."""
        email_client, sms_client = clients
        email_client.send.side_effect = [ConnectionError("reset"), None]
        service = NotificationService(email_client, sms_client, sleep=sleep)

        assert service.send_email("user@example.com", "Subject", "Body") is True
        assert email_client.send.call_count == 2
        sleep.assert_called_once_with(RETRY_DELAY_SECONDS)

    def test_send_email_raises_after_exhausting_every_attempt(self, clients, sleep):
        """Three failures end in NotificationError and two waits, not three."""
        email_client, sms_client = clients
        email_client.send.side_effect = TimeoutError("gateway timed out")
        service = NotificationService(email_client, sms_client, sleep=sleep)

        with pytest.raises(NotificationError, match="email delivery failed after 3 attempts"):
            service.send_email("user@example.com", "Subject", "Body")

        assert email_client.send.call_count == 3
        assert sleep.call_args_list == [
            call(RETRY_DELAY_SECONDS),
            call(RETRY_DELAY_SECONDS * 2),
        ]

    def test_send_email_keeps_the_last_transport_failure_as_the_cause(self, clients, sleep):
        """The error that ended the retries is chained onto NotificationError."""
        email_client, sms_client = clients
        email_client.send.side_effect = OSError("socket closed")
        service = NotificationService(email_client, sms_client, max_attempts=1, sleep=sleep)

        with pytest.raises(NotificationError) as failure:
            service.send_email("user@example.com", "Subject", "Body")

        assert isinstance(failure.value.__cause__, OSError)
        sleep.assert_not_called()

    @pytest.mark.parametrize("recipient", ["", None, "not-an-address"])
    def test_send_email_with_an_invalid_recipient_never_calls_the_gateway(
        self, clients, sleep, recipient
    ):
        """A bad address is rejected locally, before any network call."""
        email_client, sms_client = clients
        service = NotificationService(email_client, sms_client, sleep=sleep)

        with pytest.raises(NotificationError, match="valid recipient"):
            service.send_email(recipient, "Subject", "Body")

        email_client.send.assert_not_called()

    def test_send_sms_with_a_valid_number_reaches_the_gateway(self, clients, sleep):
        """The SMS channel forwards the number and the message unchanged."""
        email_client, sms_client = clients
        service = NotificationService(email_client, sms_client, sleep=sleep)

        assert service.send_sms("+15550100100", "Task is overdue") is True
        sms_client.send.assert_called_once_with("+15550100100", "Task is overdue")

    @pytest.mark.parametrize("number", ["", "12345"])
    def test_send_sms_with_an_invalid_number_never_calls_the_gateway(
        self, clients, sleep, number
    ):
        """A number shorter than eight characters is rejected locally."""
        email_client, sms_client = clients
        service = NotificationService(email_client, sms_client, sleep=sleep)

        with pytest.raises(NotificationError, match="valid phone number"):
            service.send_sms(number, "Task is overdue")

        sms_client.send.assert_not_called()

    def test_send_sms_with_an_empty_message_is_rejected(self, clients, sleep):
        """There is nothing to deliver, so nothing is sent."""
        email_client, sms_client = clients
        service = NotificationService(email_client, sms_client, sleep=sleep)

        with pytest.raises(NotificationError, match="cannot be empty"):
            service.send_sms("+15550100100", "")

        sms_client.send.assert_not_called()

    def test_send_sms_retries_like_the_email_channel(self, clients, sleep):
        """Both channels share the same retry loop."""
        email_client, sms_client = clients
        sms_client.send.side_effect = [ConnectionError("reset"), None]
        service = NotificationService(email_client, sms_client, sleep=sleep)

        assert service.send_sms("+15550100100", "Task is overdue") is True
        assert sms_client.send.call_count == 2

    def test_a_retry_budget_below_one_is_rejected_at_construction(self, clients):
        """A service that would never try at all is a configuration error."""
        email_client, sms_client = clients

        with pytest.raises(ValueError, match="at least 1"):
            NotificationService(email_client, sms_client, max_attempts=0)

    def test_the_default_sleep_is_the_real_one(self, clients):
        """Production code keeps time.sleep; only tests replace it."""
        email_client, sms_client = clients

        assert NotificationService(email_client, sms_client).sleep is time.sleep


class TestSearchDateFilters:
    """The date side of search_tasks, which the first suites never reached."""

    @pytest.fixture
    def dated_service(self, task_service, mock_repository, future_date):
        """Service whose repository returns three tasks with known due dates."""
        soon = Task("Due tomorrow", "", TaskPriority.LOW, future_date - timedelta(days=6))
        later = Task("Due next month", "", TaskPriority.LOW, future_date + timedelta(days=23))
        undated = Task("No deadline")
        mock_repository.find_all.return_value = [soon, later, undated]
        return task_service

    def test_search_with_an_open_ended_lower_bound_keeps_later_tasks(
        self, dated_service, future_date
    ):
        """``(after, None)`` drops everything due before that moment."""
        results = dated_service.search_tasks(due_between=(future_date, None))

        assert [task.title for task in results] == ["Due next month"]

    def test_search_with_an_open_ended_upper_bound_keeps_earlier_tasks(
        self, dated_service, future_date
    ):
        """``(None, before)`` drops everything due after that moment."""
        results = dated_service.search_tasks(due_between=(None, future_date))

        assert [task.title for task in results] == ["Due tomorrow"]

    def test_search_within_a_range_keeps_only_what_falls_inside(self, dated_service, future_date):
        """Both ends together describe a window."""
        window = (future_date - timedelta(days=7), future_date + timedelta(days=30))

        results = dated_service.search_tasks(due_between=window)

        assert [task.title for task in results] == ["Due tomorrow", "Due next month"]

    def test_search_with_a_date_filter_excludes_tasks_without_a_due_date(
        self, dated_service, future_date
    ):
        """A task with no due date cannot satisfy a date window."""
        results = dated_service.search_tasks(due_between=(None, future_date + timedelta(days=90)))

        assert "No deadline" not in [task.title for task in results]

    def test_search_includes_a_task_due_exactly_at_the_lower_bound(
        self, task_service, mock_repository, future_date
    ):
        """The window is inclusive, so the first instant counts as inside it."""
        task = Task("Due on the boundary", "", TaskPriority.LOW, future_date)
        mock_repository.find_all.return_value = [task]

        assert task_service.search_tasks(due_between=(future_date, None)) == [task]

    def test_search_includes_a_task_due_exactly_at_the_upper_bound(
        self, task_service, mock_repository, future_date
    ):
        """The last instant of the window counts as inside it too."""
        task = Task("Due on the boundary", "", TaskPriority.LOW, future_date)
        mock_repository.find_all.return_value = [task]

        assert task_service.search_tasks(due_between=(None, future_date)) == [task]

    def test_search_with_an_empty_range_pair_behaves_as_no_filter(self, dated_service):
        """``(None, None)`` filters nothing out, undated tasks included."""
        assert len(dated_service.search_tasks(due_between=(None, None))) == 3

    def test_search_with_a_window_that_matches_nothing_returns_an_empty_list(
        self, dated_service, future_date
    ):
        """An empty result is a list, not None."""
        window = (future_date + timedelta(days=200), future_date + timedelta(days=300))

        assert dated_service.search_tasks(due_between=window) == []
