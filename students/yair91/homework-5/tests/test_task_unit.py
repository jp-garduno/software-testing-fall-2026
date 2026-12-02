"""Unit tests for the Task model.

Every test here touches one model method and nothing else: no repository, no
notification gateway, no database, no file system. Where "now" matters the
clock is replaced with :func:`unittest.mock.patch`, so the result does not
depend on how long the suite takes to run.
"""

from datetime import datetime, timedelta
from unittest.mock import patch

import pytest

from src.task import (
    DESCRIPTION_MAX_LENGTH,
    TITLE_MAX_LENGTH,
    TITLE_MIN_LENGTH,
    InvalidTransitionError,
    Task,
    TaskPriority,
    TaskStatus,
    ValidationError,
    current_time,
)


class TestTaskCreation:
    """Construction and the validation rules it applies."""

    def test_task_creation_with_valid_data_sets_every_field(self, future_date):
        """A task built from valid data keeps its data and starts in TODO."""
        task = Task("Write unit tests", "Complete homework 5", TaskPriority.HIGH, future_date)

        assert task.title == "Write unit tests"
        assert task.description == "Complete homework 5"
        assert task.status is TaskStatus.TODO
        assert task.priority is TaskPriority.HIGH
        assert task.due_date == future_date
        assert task.task_id is None

    def test_task_creation_with_defaults_uses_low_priority_and_no_due_date(self):
        """Only the title is required; the rest falls back to defaults."""
        task = Task("Buy milk")

        assert task.description == ""
        assert task.priority is TaskPriority.LOW
        assert task.due_date is None

    def test_task_creation_with_future_due_date_is_accepted(self, future_date):
        """A due date after now passes validation."""
        task = Task("Prepare the demo", due_date=future_date)

        assert task.due_date == future_date

    def test_task_creation_with_past_due_date_raises(self, past_date):
        """A due date before now is rejected."""
        with pytest.raises(ValidationError, match="must be in the future"):
            Task("Prepare the demo", due_date=past_date)

    def test_task_creation_with_invalid_title_too_short_raises(self):
        """A title of two characters is below the minimum."""
        with pytest.raises(ValidationError, match="at least 3 characters"):
            Task("ab")

    def test_task_creation_with_title_at_minimum_length_is_accepted(self):
        """Three characters is the smallest accepted title."""
        task = Task("a" * TITLE_MIN_LENGTH)

        assert len(task.title) == TITLE_MIN_LENGTH

    def test_task_creation_with_invalid_title_too_long_raises(self):
        """A title of 101 characters is above the maximum."""
        with pytest.raises(ValidationError, match="not exceed 100 characters"):
            Task("a" * (TITLE_MAX_LENGTH + 1))

    def test_task_creation_with_title_at_maximum_length_is_accepted(self):
        """100 characters is the longest accepted title."""
        task = Task("a" * TITLE_MAX_LENGTH)

        assert len(task.title) == TITLE_MAX_LENGTH

    def test_task_creation_with_empty_title_raises(self):
        """An empty title is missing, not short."""
        with pytest.raises(ValidationError, match="Title is required"):
            Task("")

    def test_task_creation_with_whitespace_title_raises(self):
        """A title of spaces is treated as missing."""
        with pytest.raises(ValidationError, match="Title is required"):
            Task("    ")

    def test_task_creation_with_non_string_title_raises(self):
        """A title that is not text is rejected before the length checks."""
        with pytest.raises(ValidationError, match="Title is required"):
            Task(42)

    def test_task_creation_strips_surrounding_whitespace_from_title(self):
        """Padding around a title is not part of the title."""
        task = Task("  Refactor the parser  ")

        assert task.title == "Refactor the parser"

    def test_task_creation_with_description_at_limit_is_accepted(self):
        """500 characters is the longest accepted description."""
        task = Task("Write the report", "d" * DESCRIPTION_MAX_LENGTH)

        assert len(task.description) == DESCRIPTION_MAX_LENGTH

    def test_task_creation_with_description_over_limit_raises(self):
        """501 characters is above the description maximum."""
        with pytest.raises(ValidationError, match="not exceed 500 characters"):
            Task("Write the report", "d" * (DESCRIPTION_MAX_LENGTH + 1))

    def test_task_creation_with_non_string_description_raises(self):
        """A description that is not text is rejected."""
        with pytest.raises(ValidationError, match="must be text"):
            Task("Write the report", ["not", "text"])

    def test_task_creation_with_none_description_stores_empty_string(self):
        """A missing description is stored as an empty string, not None."""
        task = Task("Write the report", None)

        assert task.description == ""

    def test_task_creation_with_invalid_priority_raises(self):
        """A priority outside the enum is rejected."""
        with pytest.raises(ValidationError, match="must be a TaskPriority"):
            Task("Write the report", priority="URGENT")

    def test_task_creation_with_non_datetime_due_date_raises(self):
        """A due date that is not a datetime is rejected."""
        with pytest.raises(ValidationError, match="must be a datetime"):
            Task("Write the report", due_date="2027-01-01")

    def test_task_creation_sets_timestamps_from_the_clock(self):
        """created_at and updated_at both come from a single reading of now."""
        frozen = datetime(2026, 3, 1, 9, 30)

        with patch("src.task.current_time", return_value=frozen):
            task = Task("Stamp the task")

        assert task.created_at == frozen
        assert task.updated_at == frozen


class TestStatusTransitions:
    """The TODO to IN_PROGRESS to DONE to ARCHIVED lifecycle."""

    def test_can_transition_todo_to_in_progress_is_true(self, todo_task):
        """Starting a task is the forward move out of TODO."""
        assert todo_task.can_transition(TaskStatus.IN_PROGRESS) is True

    def test_can_transition_in_progress_to_done_is_true(self, todo_task):
        """Finishing a task is the forward move out of IN_PROGRESS."""
        todo_task.status = TaskStatus.IN_PROGRESS

        assert todo_task.can_transition(TaskStatus.DONE) is True

    def test_cannot_transition_done_to_in_progress(self, todo_task):
        """A finished task cannot be reopened."""
        todo_task.status = TaskStatus.DONE

        assert todo_task.can_transition(TaskStatus.IN_PROGRESS) is False

    def test_cannot_transition_todo_to_done_skipping_in_progress(self, todo_task):
        """The lifecycle has no shortcut from TODO to DONE."""
        assert todo_task.can_transition(TaskStatus.DONE) is False

    def test_cannot_transition_to_the_same_status(self, todo_task):
        """Re-entering the current state is not a transition."""
        assert todo_task.can_transition(TaskStatus.TODO) is False

    @pytest.mark.parametrize(
        "status", [TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.DONE]
    )
    def test_can_transition_any_state_to_archived(self, todo_task, status):
        """Archiving is allowed from every non-archived state."""
        todo_task.status = status

        assert todo_task.can_transition(TaskStatus.ARCHIVED) is True

    @pytest.mark.parametrize(
        "status", [TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.DONE, TaskStatus.ARCHIVED]
    )
    def test_archived_cannot_transition_to_any_state(self, todo_task, status):
        """ARCHIVED is terminal, including towards itself."""
        todo_task.status = TaskStatus.ARCHIVED

        assert todo_task.can_transition(status) is False

    def test_transition_to_valid_status_updates_status_and_timestamp(self, todo_task):
        """A legal move changes the status and refreshes updated_at."""
        later = datetime.now() + timedelta(minutes=5)

        with patch("src.task.current_time", return_value=later):
            todo_task.transition_to(TaskStatus.IN_PROGRESS)

        assert todo_task.status is TaskStatus.IN_PROGRESS
        assert todo_task.updated_at == later

    def test_transition_to_invalid_status_raises_and_keeps_status(self, todo_task):
        """A rejected move leaves the task exactly as it was."""
        todo_task.status = TaskStatus.DONE

        with pytest.raises(InvalidTransitionError, match="Invalid transition from DONE to TODO"):
            todo_task.transition_to(TaskStatus.TODO)

        assert todo_task.status is TaskStatus.DONE

    def test_transition_to_non_status_value_raises_validation_error(self, todo_task):
        """A status outside the enum is a validation problem, not a transition one."""
        with pytest.raises(ValidationError, match="must be a TaskStatus"):
            todo_task.transition_to("DONE")


class TestOverdueDetection:
    """Overdue is due_date in the past and the task still open."""

    def test_is_overdue_when_past_due_and_not_done(self, make_overdue_task):
        """An open task past its due date is overdue."""
        assert make_overdue_task().is_overdue() is True

    def test_is_not_overdue_when_past_due_but_done(self, make_overdue_task):
        """A finished task is never overdue."""
        task = make_overdue_task()
        task.status = TaskStatus.DONE

        assert task.is_overdue() is False

    def test_is_not_overdue_when_past_due_but_archived(self, make_overdue_task):
        """An archived task is never overdue."""
        task = make_overdue_task()
        task.status = TaskStatus.ARCHIVED

        assert task.is_overdue() is False

    def test_is_not_overdue_when_future_due_date(self, todo_task):
        """A task due next week is not overdue."""
        assert todo_task.is_overdue() is False

    def test_is_not_overdue_without_due_date(self):
        """A task with no due date can never be late."""
        assert Task("Someday maybe").is_overdue() is False

    def test_is_not_overdue_exactly_at_the_due_date(self, future_date):
        """The due date itself is still on time: the rule is strictly later."""
        task = Task("Submit the homework", due_date=future_date)

        with patch("src.task.current_time", return_value=future_date):
            assert task.is_overdue() is False

    def test_is_overdue_one_second_after_the_due_date(self, future_date):
        """One second past the due date is already late."""
        task = Task("Submit the homework", due_date=future_date)

        with patch("src.task.current_time", return_value=future_date + timedelta(seconds=1)):
            assert task.is_overdue() is True


class TestPriorityComparison:
    """compare_priority returns 1, -1 or 0."""

    def test_priority_comparison_urgent_higher_than_high(self):
        """URGENT outranks HIGH."""
        urgent = Task("Fix production", priority=TaskPriority.URGENT)
        high = Task("Fix the build", priority=TaskPriority.HIGH)

        assert urgent.compare_priority(high) == 1

    def test_priority_comparison_low_lower_than_medium(self):
        """LOW is outranked by MEDIUM."""
        low = Task("Tidy the backlog", priority=TaskPriority.LOW)
        medium = Task("Answer the email", priority=TaskPriority.MEDIUM)

        assert low.compare_priority(medium) == -1

    def test_priority_comparison_equal_priorities_returns_zero(self):
        """Two tasks at the same level compare equal."""
        first = Task("First chore", priority=TaskPriority.MEDIUM)
        second = Task("Second chore", priority=TaskPriority.MEDIUM)

        assert first.compare_priority(second) == 0


class TestTitleMatching:
    """matches_title drives the partial-title search."""

    def test_matches_title_with_partial_term_is_true(self, todo_task):
        """A fragment of the title matches."""
        assert todo_task.matches_title("unit") is True

    def test_matches_title_ignores_case_and_padding(self, todo_task):
        """Matching is case insensitive and ignores surrounding spaces."""
        assert todo_task.matches_title("  WRITE  ") is True

    def test_matches_title_with_absent_term_is_false(self, todo_task):
        """A fragment that is not in the title does not match."""
        assert todo_task.matches_title("deploy") is False

    def test_matches_title_with_empty_term_matches_everything(self, todo_task):
        """An empty search term is no filter at all."""
        assert todo_task.matches_title("") is True


class TestSerialization:
    """to_dict and from_dict are the repository's contract with the model."""

    def test_to_dict_returns_primitive_values(self, future_date):
        """Enums become their values and datetimes become ISO strings."""
        task = Task("Export the row", "body", TaskPriority.HIGH, future_date)
        task.task_id = 7

        row = task.to_dict()

        assert row["task_id"] == 7
        assert row["title"] == "Export the row"
        assert row["status"] == "TODO"
        assert row["priority"] == 3
        assert row["due_date"] == future_date.isoformat()

    def test_to_dict_without_due_date_stores_none(self):
        """A task with no due date serialises the field as None."""
        assert Task("No deadline").to_dict()["due_date"] is None

    def test_from_dict_restores_every_field(self, future_date):
        """A row round-trips back into an equal task."""
        original = Task("Round trip", "body", TaskPriority.URGENT, future_date)
        original.task_id = 3
        original.status = TaskStatus.IN_PROGRESS

        restored = Task.from_dict(original.to_dict())

        assert restored.task_id == 3
        assert restored.title == "Round trip"
        assert restored.description == "body"
        assert restored.status is TaskStatus.IN_PROGRESS
        assert restored.priority is TaskPriority.URGENT
        assert restored.due_date == future_date
        assert restored.created_at == original.created_at
        assert restored.updated_at == original.updated_at

    def test_from_dict_accepts_a_row_whose_due_date_is_already_past(self, make_overdue_task):
        """Loading must not re-apply the future-due-date rule."""
        row = make_overdue_task().to_dict()

        restored = Task.from_dict(row)

        assert restored.is_overdue() is True

    def test_from_dict_without_due_date_leaves_it_empty(self):
        """A stored row with no due date loads as a task with none."""
        restored = Task.from_dict(Task("No deadline").to_dict())

        assert restored.due_date is None


class TestModelHelpers:
    """Small helpers used across the model."""

    def test_touch_refreshes_updated_at_only(self, todo_task):
        """touch moves updated_at forward and leaves created_at alone."""
        created = todo_task.created_at
        later = datetime.now() + timedelta(hours=1)

        with patch("src.task.current_time", return_value=later):
            todo_task.touch()

        assert todo_task.updated_at == later
        assert todo_task.created_at == created

    def test_repr_contains_title_status_and_priority(self, todo_task):
        """The representation is readable in a failure message."""
        text = repr(todo_task)

        assert "Write unit tests" in text
        assert "TODO" in text

    def test_current_time_returns_a_datetime(self):
        """The clock helper returns a real datetime when nothing patches it."""
        assert isinstance(current_time(), datetime)
