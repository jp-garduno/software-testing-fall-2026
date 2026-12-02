"""Performance measurements taken with Selenium (bonus option C).

The numbers these tests write into `results/performance-selenium.md` are the
ones quoted in COMPARISON_REPORT.md. The ceilings are deliberately loose: they
are there to catch an application that has stopped responding, not to grade the
network of whoever runs the suite.
"""

from pages.todo_page import TodoPage
from support.artifacts import write_table
from support.metrics import elapsed_ms, page_load_ms

BATCH_SIZE = 10
PAGE_LOAD_CEILING_MS = 15000
OPERATION_CEILING_MS = 30000


def test_page_load_repeat_navigation_completes_within_the_ceiling(todo_page: TodoPage) -> None:
    # Arrange: the fixture has already opened the page once, so this is a
    # repeat navigation with the assets in the browser cache
    todo_page.navigate()

    # Act
    load_ms = page_load_ms(todo_page.driver)

    # Assert
    assert 0 < load_ms < PAGE_LOAD_CEILING_MS
    write_table(
        "performance-selenium-page-load.md",
        ("Measurement", "Milliseconds"),
        [("Navigation Timing loadEventEnd, repeat navigation", f"{load_ms:.1f}")],
    )


def test_list_operations_batch_of_ten_items_completes_within_the_ceiling(todo_page: TodoPage) -> None:
    # Arrange
    labels = [f"Task {number}" for number in range(1, BATCH_SIZE + 1)]

    # Act
    def add_all() -> None:
        for label in labels:
            todo_page.add_todo(label)

    add_ms = elapsed_ms(add_all)
    toggle_all_ms = elapsed_ms(todo_page.toggle_all)
    filter_ms = elapsed_ms(todo_page.footer.filter_completed)
    clear_ms = elapsed_ms(todo_page.footer.clear_completed)

    # Assert
    assert todo_page.get_todo_count() == 0
    assert max(add_ms, toggle_all_ms, filter_ms, clear_ms) < OPERATION_CEILING_MS
    write_table(
        "performance-selenium-operations.md",
        ("Operation", "Items", "Total ms", "Ms per item"),
        [
            ("Add items one by one", BATCH_SIZE, f"{add_ms:.1f}", f"{add_ms / BATCH_SIZE:.1f}"),
            ("Toggle all", BATCH_SIZE, f"{toggle_all_ms:.1f}", "-"),
            ("Switch to the Completed filter", BATCH_SIZE, f"{filter_ms:.1f}", "-"),
            ("Clear completed", BATCH_SIZE, f"{clear_ms:.1f}", "-"),
        ],
    )
