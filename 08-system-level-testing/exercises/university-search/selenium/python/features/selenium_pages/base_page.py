"""Base class with the Selenium helpers every page object shares."""

from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support.ui import WebDriverWait

TIMEOUT = 15  # seconds


class BasePage:
    """Wraps the driver and the explicit waits."""

    def __init__(self, driver: WebDriver):
        self.driver = driver
        # Some headers are redrawn by JavaScript right after loading: an element
        # found a moment ago can go stale, so the wait just tries again.
        self.wait = WebDriverWait(
            driver, TIMEOUT, ignored_exceptions=[StaleElementReferenceException]
        )

    def first_visible(self, locator: tuple[str, str]) -> WebElement | None:
        """Returns the first visible element of the locator right now, or None.

        These sites repeat the same element (a desktop and a mobile header), so
        find_element() alone can return a hidden copy that cannot be clicked.
        """
        return next(
            (e for e in self.driver.find_elements(*locator) if e.is_displayed()), None
        )

    def visible(self, locator: tuple[str, str]) -> WebElement:
        """Waits for the first visible element of the locator."""
        return self.wait.until(
            lambda _: self.first_visible(locator),
            message=f"no visible element for {locator}",
        )

    def all_visible(self, locator: tuple[str, str]) -> list[WebElement]:
        """Waits until at least one element of the locator is visible and returns all visible ones."""
        self.visible(locator)
        return [e for e in self.driver.find_elements(*locator) if e.is_displayed()]
