"""Home page of ITESO."""

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from .base_page import BasePage
from .google_cse_results_page import GoogleCseResultsPage


class ItesoHomePage(BasePage):
    """https://www.iteso.mx: the magnifier in the header opens a search box."""

    URL = "https://www.iteso.mx"
    SEARCH_ICON = (By.ID, "icon-search")
    SEARCH_BOX = (By.ID, "ipt-search")

    def open(self) -> None:
        """Opens the home page."""
        self.driver.get(self.URL)

    def search(self, term: str) -> GoogleCseResultsPage:
        """Searches the term and returns the results page."""
        self.visible(self.SEARCH_ICON).click()
        box = self.visible(self.SEARCH_BOX)
        box.send_keys(term)
        box.send_keys(Keys.RETURN)
        self.wait.until(lambda d: "/search?" in d.current_url)
        return GoogleCseResultsPage(self.driver)
