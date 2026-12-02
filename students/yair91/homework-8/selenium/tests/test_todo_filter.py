"""Selenium tests for the three filters and the item counter."""

import pytest

from pages.todo_page import TodoPage
from support.artifacts import save_screenshot

# Taking a fixture by its name is the pytest convention, not a shadowed value.
# pylint: disable=redefined-outer-name


@pytest.fixture
def mixed_list(todo_page: TodoPage) -> TodoPage:
    """Return a page with three items, the second of them completed."""
    for text in ["Task 1", "Task 2", "Task 3"]:
        todo_page.add_todo(text)
    todo_page.toggle_todo(1)
    return todo_page


def test_filter_all_mixed_list_shows_every_item(mixed_list: TodoPage) -> None:
    # Arrange: the fixture leaves the All filter selected
    # Act
    mixed_list.footer.filter_all()

    # Assert
    assert mixed_list.get_visible_todos() == ["Task 1", "Task 2", "Task 3"]
    assert mixed_list.footer.get_selected_filter() == "All"
    save_screenshot(mixed_list.driver, "06-filter-all")


def test_filter_active_mixed_list_shows_only_unfinished_items(mixed_list: TodoPage) -> None:
    # Act
    mixed_list.footer.filter_active()

    # Assert
    assert mixed_list.get_visible_todos() == ["Task 1", "Task 3"]
    assert mixed_list.footer.get_selected_filter() == "Active"
    save_screenshot(mixed_list.driver, "07-filter-active")


def test_filter_completed_mixed_list_shows_only_finished_items(mixed_list: TodoPage) -> None:
    # Act
    mixed_list.footer.filter_completed()

    # Assert
    assert mixed_list.get_visible_todos() == ["Task 2"]
    assert mixed_list.footer.get_selected_filter() == "Completed"
    save_screenshot(mixed_list.driver, "08-filter-completed")


def test_active_count_one_of_three_completed_reports_two_items_left(mixed_list: TodoPage) -> None:
    # Assert
    assert mixed_list.footer.get_active_count() == 2


def test_filter_active_item_completed_while_filtered_disappears_from_the_view(mixed_list: TodoPage) -> None:
    # Arrange
    mixed_list.footer.filter_active()

    # Act
    mixed_list.toggle_todo(0)

    # Assert
    assert mixed_list.get_visible_todos() == ["Task 3"]


def test_clear_completed_list_without_completed_items_hides_the_button(todo_page: TodoPage) -> None:
    # Arrange
    todo_page.add_todo("Only active task")

    # Assert
    assert todo_page.footer.is_clear_completed_visible() is False
