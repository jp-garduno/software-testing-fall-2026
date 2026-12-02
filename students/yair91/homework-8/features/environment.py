"""behave hooks: one browser for the run and an empty list for every scenario.

The step definitions drive the same page objects as the Selenium suite, so the
`selenium/` folder has to be importable before they are loaded.
"""

import sys
from pathlib import Path

from behave.model import Scenario
from behave.runner import Context

SELENIUM_ROOT = Path(__file__).resolve().parents[1] / "selenium"
if str(SELENIUM_ROOT) not in sys.path:
    sys.path.insert(0, str(SELENIUM_ROOT))

# pylint: disable=wrong-import-position
from pages.todo_page import TodoPage
from support.artifacts import save_screenshot
from support.browser import site_unreachable_reason, start_browser


def before_all(context: Context) -> None:
    """Start the shared browser, or record why the run cannot use one."""
    context.driver = None
    context.skip_reason = site_unreachable_reason(TodoPage.URL)
    if context.skip_reason:
        return
    context.driver, context.skip_reason = start_browser()


def before_scenario(context: Context, scenario: Scenario) -> None:
    """Give the scenario an empty list, or skip it when there is no browser."""
    if context.skip_reason:
        scenario.skip(context.skip_reason)
        return
    context.todo_page = TodoPage(context.driver)
    context.todo_page.reset()


def after_scenario(context: Context, scenario: Scenario) -> None:
    """Keep a screenshot of the final state of every scenario that ran."""
    if context.driver is None:
        return
    save_screenshot(context.driver, _slug(scenario.name), folder="behave")


def after_all(context: Context) -> None:
    """Close the browser the run shared."""
    if context.driver is not None:
        context.driver.quit()


def _slug(name: str) -> str:
    """Turn a scenario name into a file name."""
    cleaned = "".join(character if character.isalnum() else "-" for character in name.lower())
    return "-".join(part for part in cleaned.split("-") if part)
