"""Page object for the TodoMVC React list: the header input and the item list."""

from typing import List, Tuple

from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.chrome.webdriver import WebDriver
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from .todo_footer import TodoFooter

DEFAULT_TIMEOUT = 10

LABEL_TEXTS = (
    "return Array.prototype.map.call("
    "document.querySelectorAll('ul.todo-list li label'),"
    "function (label) { return label.textContent; });"
)


class TodoPage:
    """Everything a test can do with the todo list, and nothing it can assert.

    Every locator of the application lives in this class or in `TodoFooter`.
    The methods wait for the state they produce before returning, so a caller
    never has to wait or sleep: `add_todo` comes back once the item is in the
    list, `delete_todo` once it is gone.
    """

    URL = "https://todomvc.com/examples/react/dist/"

    NEW_TODO_INPUT = (By.CSS_SELECTOR, "input.new-todo")
    TODO_LIST = (By.CSS_SELECTOR, "ul.todo-list")
    TODO_ITEMS = (By.CSS_SELECTOR, "ul.todo-list li")
    TODO_LABELS = (By.CSS_SELECTOR, "ul.todo-list li label")
    COMPLETED_ITEMS = (By.CSS_SELECTOR, "ul.todo-list li.completed")
    TOGGLE_ALL = (By.CSS_SELECTOR, "label.toggle-all-label")
    ITEM_TOGGLE = (By.CSS_SELECTOR, "input.toggle")
    ITEM_LABEL = (By.CSS_SELECTOR, "label")
    ITEM_DESTROY = (By.CSS_SELECTOR, "button.destroy")
    ITEM_EDIT_FIELD = (By.CSS_SELECTOR, "input.edit")

    def __init__(self, driver: WebDriver, timeout: int = DEFAULT_TIMEOUT) -> None:
        self.driver = driver
        self.wait = WebDriverWait(
            driver,
            timeout,
            ignored_exceptions=(StaleElementReferenceException,),
        )
        self.footer = TodoFooter(driver, timeout)

    def navigate(self) -> None:
        """Open the application and wait until it accepts input."""
        self.driver.get(self.URL)
        self.wait.until(EC.visibility_of_element_located(self.NEW_TODO_INPUT))

    def reset(self) -> None:
        """Open the application with an empty list.

        This build of TodoMVC keeps the list in memory only, so loading the page
        again is all it takes to isolate one test from the next. The empty list
        is waited for rather than assumed.
        """
        self.navigate()
        self._wait_for_todo_count(0)

    def submit_new_todo(self, text: str) -> None:
        """Type `text` in the header field and submit it, without waiting for an item.

        The waiting version is `add_todo`. This one exists for the inputs the
        application is expected to reject, where no item ever appears.
        """
        field = self.wait.until(EC.element_to_be_clickable(self.NEW_TODO_INPUT))
        field.send_keys(text)
        field.send_keys(Keys.ENTER)

    def add_todo(self, text: str) -> None:
        """Add one item and wait until the list has grown by one."""
        expected = self.get_todo_count() + 1
        self.submit_new_todo(text)
        self._wait_for_todo_count(expected)

    def get_todo_count(self) -> int:
        """Return how many items the list currently shows."""
        return len(self.driver.find_elements(*self.TODO_ITEMS))

    def get_visible_todos(self) -> List[str]:
        """Return the text of every item currently shown, in list order.

        No waiting here: the methods that change the list already return once
        the change is rendered, and an empty list is a legitimate answer that a
        wait would have to time out on.
        """
        return [label.text for label in self.driver.find_elements(*self.TODO_LABELS)]

    def get_item_texts(self) -> List[str]:
        """Return the text every item holds, including one whose editor is open.

        While an item is being edited the application hides its label with CSS,
        so `get_visible_todos` reports an empty string for it. Reading the DOM
        text directly is what makes the stored value observable in that state.
        """
        return list(self.driver.execute_script(LABEL_TEXTS))

    def toggle_todo(self, index: int) -> None:
        """Flip the completed state of the item at `index`.

        Under the Active or Completed filter the item leaves the view when it
        is toggled, so a shorter list also counts as the click having landed.
        """
        total = self.get_todo_count()
        was_completed = self.is_todo_completed(index)
        self._item(index).find_element(*self.ITEM_TOGGLE).click()
        self.wait.until(lambda _: self._toggle_settled(index, total, was_completed))

    def toggle_all(self) -> None:
        """Press the toggle-all control and wait for the whole list to follow it.

        The chevron the user sees is a label, and the checkbox it belongs to is
        laid out on top of it with no size of its own. A WebElement click on
        either one is refused as intercepted, so the click goes through the
        pointer, exactly where a user would put it.
        """
        total = self.get_todo_count()
        expected = 0 if self._completed_count() == total else total
        control = self.wait.until(EC.presence_of_element_located(self.TOGGLE_ALL))
        ActionChains(self.driver).click(control).perform()
        self.wait.until(lambda _: self._completed_count() == expected)

    def is_todo_completed(self, index: int) -> bool:
        """Report whether the item at `index` is marked as done."""
        return "completed" in (self._item(index).get_attribute("class") or "")

    def delete_todo(self, index: int) -> None:
        """Remove the item at `index` through its delete button.

        The button only becomes visible while the pointer is over the item, so
        the hover is part of the interaction and not a workaround.
        """
        expected = self.get_todo_count() - 1
        item = self._item(index)
        ActionChains(self.driver).move_to_element(item).perform()
        self.wait.until(EC.element_to_be_clickable(self._nth(index, self.ITEM_DESTROY))).click()
        self._wait_for_todo_count(expected)

    def edit_todo(self, index: int, new_text: str) -> None:
        """Replace the text of the item at `index` and save the change."""
        field = self._open_editor(index)
        self._clear_editor(field)
        field.send_keys(new_text)
        field.send_keys(Keys.ENTER)
        self.wait.until(lambda _: not self.is_editing(index))
        self.wait.until(EC.text_to_be_present_in_element(self._nth(index, self.ITEM_LABEL), new_text))

    def abandon_edit(self, index: int, draft: str) -> None:
        """Open the editor of the item at `index`, type `draft` and press Escape.

        Nothing is saved: the draft only lives in the editor until it is
        submitted, so the item keeps its stored text.
        """
        field = self._open_editor(index)
        field.send_keys(draft)
        field.send_keys(Keys.ESCAPE)

    def is_editing(self, index: int) -> bool:
        """Report whether the item at `index` has its inline editor open."""
        return "editing" in (self._item(index).get_attribute("class") or "")

    def _item(self, index: int) -> WebElement:
        """Return the list item at `index`, waiting for the list to have that many."""
        self.wait.until(lambda driver: len(driver.find_elements(*self.TODO_ITEMS)) > index)
        return self.driver.find_elements(*self.TODO_ITEMS)[index]

    def _nth(self, index: int, child: Tuple[str, str]) -> Tuple[str, str]:
        """Build a locator for `child` inside the list item at `index`."""
        return By.CSS_SELECTOR, f"ul.todo-list li:nth-child({index + 1}) {child[1]}"

    def _toggle_settled(self, index: int, total: int, was_completed: bool) -> bool:
        """Report whether a toggle click has taken effect in the rendered list."""
        items = self.driver.find_elements(*self.TODO_ITEMS)
        if len(items) != total:
            return True
        return ("completed" in (items[index].get_attribute("class") or "")) is not was_completed

    def _completed_count(self) -> int:
        """Return how many of the shown items are marked as done."""
        return len(self.driver.find_elements(*self.COMPLETED_ITEMS))

    def _wait_for_todo_count(self, expected: int) -> None:
        """Wait until the list shows exactly `expected` items."""
        self.wait.until(lambda driver: len(driver.find_elements(*self.TODO_ITEMS)) == expected)

    def _open_editor(self, index: int) -> WebElement:
        """Double-click the item at `index` and return its editor field."""
        ActionChains(self.driver).double_click(self._item(index).find_element(*self.ITEM_LABEL)).perform()
        self.wait.until(lambda _: self.is_editing(index))
        return self.wait.until(EC.element_to_be_clickable(self._nth(index, self.ITEM_EDIT_FIELD)))

    @staticmethod
    def _clear_editor(field: WebElement) -> None:
        """Empty the editor field with the keyboard.

        `WebElement.clear` makes React re-render the item and the reference to
        the field goes stale, and a select-all shortcut needs a different
        modifier on every platform. Walking back over the text works on all of
        them.
        """
        current = field.get_attribute("value") or ""
        field.send_keys(Keys.END)
        field.send_keys(Keys.BACK_SPACE * len(current))
