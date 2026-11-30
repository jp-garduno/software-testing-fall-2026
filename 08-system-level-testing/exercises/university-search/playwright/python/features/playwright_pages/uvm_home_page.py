"""Home page of UVM."""

import re

from .base_page import BasePage
from .google_cse_results_page import GoogleCseResultsPage
from .uvm_results_page import UvmResultsPage


class UvmHomePage(BasePage):
    """https://uvm.mx: the site serves two headers, and the test must work with both.

    - New header: the search box is visible, and the results open in estudia.uvm.mx/results?term=...
    - Old header: a magnifier opens the search box, and the results open in uvm.mx/buscar?q=...
    """

    URL = "https://uvm.mx"
    SEARCH_ICON = "#icon-search:visible"  # old header only
    SEARCH_BOX = "#buscartxt:visible"  # both headers

    def search(self, term: str) -> GoogleCseResultsPage:
        """Searches the term and returns the page object of the results page the site opened."""
        box = self.page.locator(self.SEARCH_BOX).first
        icon = self.page.locator(self.SEARCH_ICON).first
        box.or_(icon).first.wait_for()  # whichever header the site served
        if not box.is_visible():  # old header: open the box first
            icon.click()
        box.fill(term)
        box.press("Enter")
        self.page.wait_for_url(re.compile(r"/(buscar|results)\?"))
        if "/buscar?" in self.page.url:
            return GoogleCseResultsPage(self.page)
        return UvmResultsPage(self.page)
