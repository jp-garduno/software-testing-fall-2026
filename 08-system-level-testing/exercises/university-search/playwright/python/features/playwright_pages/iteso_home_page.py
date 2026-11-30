"""Home page of ITESO."""

import re

from .base_page import BasePage
from .google_cse_results_page import GoogleCseResultsPage


class ItesoHomePage(BasePage):
    """https://www.iteso.mx: the magnifier in the header opens a search box."""

    URL = "https://www.iteso.mx"
    SEARCH_ICON = "#icon-search:visible"
    SEARCH_BOX = "#ipt-search"

    def search(self, term: str) -> GoogleCseResultsPage:
        """Searches the term and returns the results page."""
        self.page.locator(self.SEARCH_ICON).first.click()
        box = self.page.locator(self.SEARCH_BOX)
        box.fill(term)
        box.press("Enter")
        self.page.wait_for_url(re.compile(r"/search\?"))
        return GoogleCseResultsPage(self.page)
