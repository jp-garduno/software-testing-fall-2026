"""Fixtures for the Selenium suite.

Chrome is started once for the whole session because a start-up costs about a
second and a half, which would dominate the run. Independence between tests is
kept by `TodoPage.reset`, which loads the page again: the application holds the
list in memory, so every test starts with an empty one.
"""

# This folder is called selenium, so pylint reads the installed selenium
# package as part of the project and wants the local imports first.
# pylint: disable=wrong-import-order
# Taking a fixture by its name is the pytest convention, not a shadowed value.
# pylint: disable=redefined-outer-name

from typing import Iterator

import pytest
from selenium.webdriver.chrome.webdriver import WebDriver

from pages.todo_page import TodoPage
from support.browser import site_unreachable_reason, start_browser


@pytest.fixture(scope="session")
def driver() -> Iterator[WebDriver]:
    """Yield the headless Chrome session shared by every test.

    The suite is skipped, not failed, when the environment cannot provide a
    browser or cannot reach the application: that is a fact about the machine
    and not about the code under test. On a build agent without a browser the
    skip reason says so, and the tests still run for real anywhere Chrome can
    be resolved.
    """
    unreachable = site_unreachable_reason(TodoPage.URL)
    if unreachable:
        pytest.skip(unreachable)
    browser, reason = start_browser()
    if browser is None:
        pytest.skip(reason)
    yield browser
    browser.quit()


@pytest.fixture
def todo_page(driver: WebDriver) -> TodoPage:
    """Return the page object on an empty todo list."""
    page = TodoPage(driver)
    page.reset()
    return page
