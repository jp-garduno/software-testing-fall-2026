"""Home page of Tec de Monterrey."""

from selenium.webdriver.common.by import By

from .base_page import BasePage


class TecHomePage(BasePage):
    """https://tec.mx/es: the magnifier opens a search box that lists the results as you type.

    Unlike ITESO and UVM, this search never leaves the home page (Enter and the
    "Buscar" button do nothing), so the results are the suggestions shown under
    the box, and the same object acts as the results page.
    """

    URL = "https://tec.mx/es"
    SEARCH_ICON = (By.CSS_SELECTOR, ".menu-buscador")
    SEARCH_BOX = (By.CSS_SELECTOR, "input[data-drupal-selector='edit-search']")
    RESULT_TITLES = (
        By.CSS_SELECTOR,
        "ul.search-api-autocomplete-search .autocomplete-suggestion-label",
    )

    def open(self) -> None:
        """Opens the home page."""
        self.driver.get(self.URL)

    def search(self, term: str) -> "TecHomePage":
        """Types the term in the search box; the results appear on this same page."""
        self.visible(self.SEARCH_ICON).click()
        self.visible(self.SEARCH_BOX).send_keys(term)
        return self

    def query(self) -> str:
        """Returns the term in the search box."""
        return self.visible(self.SEARCH_BOX).get_attribute("value")

    def result_titles(self) -> list[str]:
        """Returns the titles of the suggested results."""
        return [e.text for e in self.all_visible(self.RESULT_TITLES) if e.text]
