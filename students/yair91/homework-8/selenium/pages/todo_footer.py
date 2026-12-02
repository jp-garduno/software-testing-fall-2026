"""Page object for the footer of the TodoMVC application: counter and filters."""

from typing import Tuple

from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.chrome.webdriver import WebDriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

DEFAULT_TIMEOUT = 10


class TodoFooter:
    """The counter, the three filter links and the clear-completed button.

    The footer is a separate component of the same page, so it gets its own
    object: the list behaviour and the filter behaviour then stay apart, and a
    test that only works with filters does not reach into the list locators.
    """

    TODO_COUNT = (By.CSS_SELECTOR, "span.todo-count")
    FILTER_ALL = (By.CSS_SELECTOR, "ul.filters a[href='#/']")
    FILTER_ACTIVE = (By.CSS_SELECTOR, "ul.filters a[href='#/active']")
    FILTER_COMPLETED = (By.CSS_SELECTOR, "ul.filters a[href='#/completed']")
    SELECTED_FILTER = (By.CSS_SELECTOR, "ul.filters a.selected")
    CLEAR_COMPLETED = (By.CSS_SELECTOR, "button.clear-completed")

    def __init__(self, driver: WebDriver, timeout: int = DEFAULT_TIMEOUT) -> None:
        self.driver = driver
        self.wait = WebDriverWait(
            driver,
            timeout,
            ignored_exceptions=(StaleElementReferenceException,),
        )

    def get_active_count(self) -> int:
        """Return the number of items the footer reports as still to do."""
        text = self.wait.until(EC.visibility_of_element_located(self.TODO_COUNT)).text
        return int(text.split()[0])

    def filter_all(self) -> None:
        """Show every item."""
        self._select(self.FILTER_ALL, "All")

    def filter_active(self) -> None:
        """Show only the items that are not completed."""
        self._select(self.FILTER_ACTIVE, "Active")

    def filter_completed(self) -> None:
        """Show only the items that are completed."""
        self._select(self.FILTER_COMPLETED, "Completed")

    def get_selected_filter(self) -> str:
        """Return the label of the filter currently highlighted."""
        return self.wait.until(EC.visibility_of_element_located(self.SELECTED_FILTER)).text

    def clear_completed(self) -> None:
        """Press the button that removes every completed item."""
        self.wait.until(EC.element_to_be_clickable(self.CLEAR_COMPLETED)).click()

    def is_clear_completed_visible(self) -> bool:
        """Report whether the clear-completed button is offered to the user."""
        elements = self.driver.find_elements(*self.CLEAR_COMPLETED)
        return bool(elements) and elements[0].is_displayed()

    def _select(self, locator: Tuple[str, str], label: str) -> None:
        """Click a filter link and wait until it is the highlighted one."""
        self.wait.until(EC.element_to_be_clickable(locator)).click()
        self.wait.until(EC.text_to_be_present_in_element(self.SELECTED_FILTER, label))
