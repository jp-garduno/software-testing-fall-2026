"""Results page of the sites that use Google Custom Search (ITESO, and UVM with its old header)."""

# The Selenium and Playwright versions of this file share their constants on purpose.
# pylint: disable=duplicate-code

from urllib.parse import parse_qs, urlparse

from .base_page import BasePage

CAPTCHA_MESSAGE = (
    "Google showed a CAPTCHA instead of the results: too many automated searches"
    " from this network. Wait a while, or use another network, and run again."
)


class GoogleCseResultsPage(BasePage):
    """Page that Google Custom Search fills with web results."""

    QUERY_PARAMETER = "q"
    RESULT_TITLES = ".gsc-webResult.gsc-result a.gs-title:visible"
    CAPTCHA = "iframe[src*='recaptcha']:visible"

    def query(self) -> str:
        """Returns the term the page searched for, read from the URL."""
        parameters = parse_qs(urlparse(self.page.url).query)
        return parameters[self.QUERY_PARAMETER][0]

    def result_titles(self) -> list[str]:
        """Returns the titles of the visible results of the first page."""
        titles = self.page.locator(self.RESULT_TITLES)
        captcha = self.page.locator(self.CAPTCHA)
        # After many automated searches from one network, Google shows a
        # CAPTCHA instead of the results: say so instead of timing out.
        titles.or_(captcha).first.wait_for()
        if captcha.count():
            raise RuntimeError(CAPTCHA_MESSAGE)
        return [title for title in titles.all_inner_texts() if title]
