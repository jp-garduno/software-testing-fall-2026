"""Selenium tests for creating, completing, deleting and editing todo items."""

from pages.todo_page import TodoPage
from support.artifacts import save_screenshot


class TestTaskCreation:
    """Adding items through the header field."""

    def test_add_todo_single_item_appears_in_list(self, todo_page: TodoPage) -> None:
        # Arrange: the fixture leaves an empty list
        # Act
        todo_page.add_todo("Buy milk")

        # Assert
        assert todo_page.get_todo_count() == 1
        assert todo_page.get_visible_todos() == ["Buy milk"]

    def test_add_todo_three_items_appear_in_insertion_order(self, todo_page: TodoPage) -> None:
        # Arrange
        wanted = ["Write report", "Review pull request", "Deploy to staging"]

        # Act
        for text in wanted:
            todo_page.add_todo(text)

        # Assert
        assert todo_page.get_visible_todos() == wanted
        save_screenshot(todo_page.driver, "01-three-items-created")

    def test_add_todo_whitespace_only_text_is_not_added(self, todo_page: TodoPage) -> None:
        # Arrange
        todo_page.submit_new_todo("   ")

        # Act: a second, valid item gives the assertion something to wait for
        todo_page.add_todo("Real task")

        # Assert
        assert todo_page.get_visible_todos() == ["Real task"]


class TestTaskCompletion:
    """Marking items as done and back."""

    def test_toggle_todo_active_item_is_marked_completed(self, todo_page: TodoPage) -> None:
        # Arrange
        todo_page.add_todo("Read book")

        # Act
        todo_page.toggle_todo(0)

        # Assert
        assert todo_page.is_todo_completed(0) is True
        assert todo_page.footer.get_active_count() == 0
        save_screenshot(todo_page.driver, "02-item-completed")

    def test_toggle_todo_completed_item_returns_to_active(self, todo_page: TodoPage) -> None:
        # Arrange
        todo_page.add_todo("Read book")
        todo_page.toggle_todo(0)

        # Act
        todo_page.toggle_todo(0)

        # Assert
        assert todo_page.is_todo_completed(0) is False
        assert todo_page.footer.get_active_count() == 1

    def test_toggle_all_active_list_completes_every_item(self, todo_page: TodoPage) -> None:
        # Arrange
        for text in ["Task 1", "Task 2", "Task 3"]:
            todo_page.add_todo(text)

        # Act
        todo_page.toggle_all()

        # Assert
        assert [todo_page.is_todo_completed(index) for index in range(3)] == [True, True, True]
        assert todo_page.footer.get_active_count() == 0


class TestTaskDeletion:
    """Removing items one by one and in bulk."""

    def test_delete_todo_active_item_is_removed_from_list(self, todo_page: TodoPage) -> None:
        # Arrange
        todo_page.add_todo("Task to keep")
        todo_page.add_todo("Task to delete")

        # Act
        todo_page.delete_todo(1)

        # Assert
        assert todo_page.get_visible_todos() == ["Task to keep"]

    def test_delete_todo_completed_item_is_removed_from_list(self, todo_page: TodoPage) -> None:
        # Arrange
        todo_page.add_todo("Finished task")
        todo_page.toggle_todo(0)

        # Act
        todo_page.delete_todo(0)

        # Assert
        assert todo_page.get_todo_count() == 0

    def test_clear_completed_mixed_list_keeps_only_active_items(self, todo_page: TodoPage) -> None:
        # Arrange
        for text in ["Active task", "Done task", "Another done task"]:
            todo_page.add_todo(text)
        todo_page.toggle_todo(1)
        todo_page.toggle_todo(2)
        save_screenshot(todo_page.driver, "03-before-clear-completed")

        # Act
        todo_page.footer.clear_completed()

        # Assert
        assert todo_page.get_visible_todos() == ["Active task"]
        assert todo_page.footer.is_clear_completed_visible() is False
        save_screenshot(todo_page.driver, "04-after-clear-completed")


class TestTaskEditing:
    """Editing an item through its inline editor."""

    def test_edit_todo_new_text_replaces_the_original(self, todo_page: TodoPage) -> None:
        # Arrange
        todo_page.add_todo("Buy bread")

        # Act
        todo_page.edit_todo(0, "Buy whole wheat bread")

        # Assert
        assert todo_page.get_visible_todos() == ["Buy whole wheat bread"]
        save_screenshot(todo_page.driver, "05-item-edited")

    def test_edit_todo_escape_pressed_leaves_the_editor_open(self, todo_page: TodoPage) -> None:
        # Arrange
        todo_page.add_todo("Original text")

        # Act
        todo_page.abandon_edit(0, " plus a draft")

        # Assert: this build of TodoMVC has no handler for Escape, so the
        # editor stays open instead of closing. README documents the deviation.
        assert todo_page.is_editing(0) is True

    def test_edit_todo_draft_not_submitted_keeps_the_stored_text(self, todo_page: TodoPage) -> None:
        # Arrange
        todo_page.add_todo("Original text")

        # Act
        todo_page.abandon_edit(0, " plus a draft")

        # Assert: the draft lives in the editor until it is submitted, so the
        # item itself still holds the text it was created with
        assert todo_page.get_item_texts() == ["Original text"]
