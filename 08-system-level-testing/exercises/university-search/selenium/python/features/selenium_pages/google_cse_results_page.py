"""Results page of the sites that use Google Custom Search (ITESO, and UVM with its old header)."""

# The Selenium and Playwright versions of this file share their constants on purpose.
# pylint: disable=duplicate-code

from urllib.parse import parse_qs, urlparse

from selenium.webdriver.common.by import By

from .base_page import BasePage

CAPTCHA_MESSAGE = (
    "Google showed a CAPTCHA instead of the results: too many automated searches"
    " from this network. Wait a while, or use another network, and run again."
)


class GoogleCseResultsPage(BasePage):
    """Page that Google Custom Search fills with web results."""

    QUERY_PARAMETER = "q"
    RESULT_TITLES = (By.CSS_SELECTOR, ".gsc-webResult.gsc-result a.gs-title")
    CAPTCHA = (By.CSS_SELECTOR, "iframe[src*='recaptcha']")

    def query(self) -> str:
        """Returns the term the page searched for, read from the URL."""
        parameters = parse_qs(urlparse(self.driver.current_url).query)
        return parameters[self.QUERY_PARAMETER][0]

    def result_titles(self) -> list[str]:
        """Returns the titles of the visible results of the first page."""
        # After many automated searches from one network, Google shows a
        # CAPTCHA instead of the results: say so instead of timing out.
        self.wait.until(
            lambda _: self.first_visible(self.RESULT_TITLES)
            or self.first_visible(self.CAPTCHA),
            message=f"no visible element for {self.RESULT_TITLES}",
        )
        if self.first_visible(self.CAPTCHA):
            raise RuntimeError(CAPTCHA_MESSAGE)
        return [e.text for e in self.all_visible(self.RESULT_TITLES) if e.text]
