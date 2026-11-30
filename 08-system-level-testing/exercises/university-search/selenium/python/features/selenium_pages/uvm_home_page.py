"""Home page of UVM."""

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from .base_page import BasePage
from .google_cse_results_page import GoogleCseResultsPage
from .uvm_results_page import UvmResultsPage


class UvmHomePage(BasePage):
    """https://uvm.mx: the site serves two headers, and the test must work with both.

    - New header: the search box is visible, and the results open in estudia.uvm.mx/results?term=...
    - Old header: a magnifier opens the search box, and the results open in uvm.mx/buscar?q=...
    """

    URL = "https://uvm.mx"
    SEARCH_ICON = (By.ID, "icon-search")  # old header only
    SEARCH_BOX = (By.ID, "buscartxt")  # both headers

    def open(self) -> None:
        """Opens the home page."""
        self.driver.get(self.URL)

    def search(self, term: str) -> GoogleCseResultsPage:
        """Searches the term and returns the page object of the results page the site opened."""
        box = self.wait.until(
            lambda _: self.first_visible(self.SEARCH_BOX)
            or self.first_visible(self.SEARCH_ICON),
            message="neither the search box nor the magnifier is visible",
        )
        if box.get_attribute("id") != "buscartxt":  # old header: open the box first
            box.click()
            box = self.visible(self.SEARCH_BOX)
        box.send_keys(term)
        box.send_keys(Keys.RETURN)
        self.wait.until(
            lambda d: "/buscar?" in d.current_url or "/results?" in d.current_url
        )
        if "/buscar?" in self.driver.current_url:
            return GoogleCseResultsPage(self.driver)
        return UvmResultsPage(self.driver)
