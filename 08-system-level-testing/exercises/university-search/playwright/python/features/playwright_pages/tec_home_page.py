"""Home page of Tec de Monterrey."""

from .base_page import BasePage


class TecHomePage(BasePage):
    """https://tec.mx/es: the magnifier opens a search box that lists the results as you type.

    Unlike ITESO and UVM, this search never leaves the home page (Enter and the
    "Buscar" button do nothing), so the results are the suggestions shown under
    the box, and the same object acts as the results page.
    """

    URL = "https://tec.mx/es"
    SEARCH_ICON = ".menu-buscador:visible"
    SEARCH_BOX = "input[data-drupal-selector='edit-search']:visible"
    RESULT_TITLES = (
        "ul.search-api-autocomplete-search .autocomplete-suggestion-label:visible"
    )

    def search(self, term: str) -> "TecHomePage":
        """Types the term in the search box; the results appear on this same page."""
        self.page.locator(self.SEARCH_ICON).first.click()
        # fill() would paste the whole term at once; the suggestions only show
        # up when the term is typed key by key, like a person does.
        self.page.locator(self.SEARCH_BOX).first.press_sequentially(term)
        return self

    def query(self) -> str:
        """Returns the term in the search box."""
        return self.page.locator(self.SEARCH_BOX).first.input_value()

    def result_titles(self) -> list[str]:
        """Returns the titles of the suggested results."""
        titles = self.page.locator(self.RESULT_TITLES)
        titles.first.wait_for()  # all_inner_texts() does not wait, so wait for the first one
        return [title for title in titles.all_inner_texts() if title]
