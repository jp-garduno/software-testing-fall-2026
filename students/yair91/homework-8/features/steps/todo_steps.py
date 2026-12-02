"""Step definitions for the todo management feature.

The steps only translate Gherkin into page object calls and check the result;
no locator appears here. `context.todo_page` is prepared by `before_scenario`.
"""

from behave import given, then, when
from behave.runner import Context

# behave builds its decorators at import time, which static analysis cannot see.
# pylint: disable=not-callable

FILTERS = {
    "All": "filter_all",
    "Active": "filter_active",
    "Completed": "filter_completed",
}


@given("I am on the todo page")
def step_open_the_application(context: Context) -> None:
    """Check that the page the hooks opened is ready and empty."""
    assert context.todo_page.get_todo_count() == 0, "the scenario did not start with an empty list"


@given('I have a todo "{text}"')
def step_given_a_todo(context: Context, text: str) -> None:
    """Create one item as the starting point of the scenario."""
    context.todo_page.add_todo(text)


@given("I have the following todos:")
def step_given_several_todos(context: Context) -> None:
    """Create the items described by the table, completing the ones marked true."""
    for index, row in enumerate(context.table):
        context.todo_page.add_todo(row["text"])
        if row["completed"].strip().lower() == "true":
            context.todo_page.toggle_todo(index)


@when('I add a todo "{text}"')
def step_add_a_todo(context: Context, text: str) -> None:
    """Add an item through the header field."""
    context.todo_page.add_todo(text)


@when("I mark the first todo as complete")
def step_toggle_the_first_todo(context: Context) -> None:
    """Flip the completed state of the first item."""
    context.todo_page.toggle_todo(0)


@when("I delete the first todo")
def step_delete_the_first_todo(context: Context) -> None:
    """Remove the first item."""
    context.todo_page.delete_todo(0)


@when('I change the first todo to "{text}"')
def step_edit_the_first_todo(context: Context, text: str) -> None:
    """Rewrite the text of the first item and save it."""
    context.todo_page.edit_todo(0, text)


@when("I clear the completed todos")
def step_clear_completed(context: Context) -> None:
    """Press the clear-completed button."""
    context.todo_page.footer.clear_completed()


@when('I filter by "{name}"')
def step_filter(context: Context, name: str) -> None:
    """Select one of the three filters by its label."""
    assert name in FILTERS, f"unknown filter: {name}"
    getattr(context.todo_page.footer, FILTERS[name])()


@then("I should see {count:d} todo(s)")
def step_check_the_count(context: Context, count: int) -> None:
    """Check how many items the list shows."""
    actual = context.todo_page.get_todo_count()
    assert actual == count, f"expected {count} todo(s), found {actual}"


@then('the first todo should be "{text}"')
def step_check_the_first_text(context: Context, text: str) -> None:
    """Check the text of the first item."""
    visible = context.todo_page.get_visible_todos()
    assert visible, "the list is empty"
    assert visible[0] == text, f"expected {text!r}, found {visible[0]!r}"


@then("the first todo should be marked as done")
def step_check_the_first_is_done(context: Context) -> None:
    """Check that the first item is completed."""
    assert context.todo_page.is_todo_completed(0), "the first todo is not marked as done"


@then("the first todo should not be marked as done")
def step_check_the_first_is_not_done(context: Context) -> None:
    """Check that the first item is active."""
    assert not context.todo_page.is_todo_completed(0), "the first todo is marked as done"


@then("the active count should be {count:d}")
def step_check_the_active_count(context: Context, count: int) -> None:
    """Check the figure the footer reports as still to do."""
    actual = context.todo_page.footer.get_active_count()
    assert actual == count, f"expected {count} item(s) left, the footer says {actual}"


@then('the selected filter should be "{name}"')
def step_check_the_selected_filter(context: Context, name: str) -> None:
    """Check which filter the footer highlights."""
    actual = context.todo_page.footer.get_selected_filter()
    assert actual == name, f"expected the {name} filter, found {actual}"
