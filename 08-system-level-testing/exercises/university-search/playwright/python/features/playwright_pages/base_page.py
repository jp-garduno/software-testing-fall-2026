"""Base class of the page objects.

Much smaller than the Selenium one: Playwright waits by itself before every
action, and the `:visible` pseudo-class skips the hidden copies of an element,
so no wait helpers are needed.
"""

from playwright.sync_api import Page


class BasePage:  # pylint: disable=too-few-public-methods
    """Wraps the Playwright page."""

    URL = ""

    def __init__(self, page: Page):
        self.page = page

    def open(self) -> None:
        """Opens the page, without waiting for every image and script to load."""
        self.page.goto(self.URL, wait_until="domcontentloaded")
