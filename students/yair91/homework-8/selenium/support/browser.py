"""Browser start-up for the Selenium suite, plus the checks it skips on.

Selenium 4.6 and newer resolve the browser and the driver through Selenium
Manager, so nothing has to be installed by hand and no chromedriver has to be
on PATH. That resolution needs network access, which is not always granted on a
build agent, so `unavailable_reason` turns a missing browser into a skip with a
readable explanation instead of an error in every test.
"""

import socket
import urllib.error
import urllib.request
from typing import Dict, Optional, Tuple

from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.webdriver import WebDriver

CHROME_ARGUMENTS = (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--window-size=1280,900",
)

PAGE_LOAD_TIMEOUT = 60
HTTP_PROBE_TIMEOUT = 20

_PROBE_CACHE: Dict[str, Optional[str]] = {}


def build_options() -> Options:
    """Return the Chrome options every run shares: headless and a fixed window."""
    options = Options()
    for argument in CHROME_ARGUMENTS:
        options.add_argument(argument)
    return options


def create_driver() -> WebDriver:
    """Start a headless Chrome session resolved by Selenium Manager."""
    driver = webdriver.Chrome(options=build_options())
    driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT)
    return driver


def site_unreachable_reason(url: str) -> Optional[str]:
    """Return why the application under test cannot be fetched, or None if it can."""
    if url in _PROBE_CACHE:
        return _PROBE_CACHE[url]
    reason = None
    try:
        with urllib.request.urlopen(url, timeout=HTTP_PROBE_TIMEOUT) as response:
            if response.status >= 400:
                reason = f"{url} answered HTTP {response.status}"
    except (urllib.error.URLError, socket.timeout, OSError) as error:
        reason = f"{url} is not reachable from this machine: {error}"
    _PROBE_CACHE[url] = reason
    return reason


def start_browser() -> Tuple[Optional[WebDriver], Optional[str]]:
    """Start Chrome and return `(driver, None)`, or `(None, reason)` on failure.

    Returning the reason instead of raising lets the caller skip the suite with
    an explanation. The run that cannot download a browser is the one where the
    error message matters most, so it is kept and reported.
    """
    try:
        return create_driver(), None
    except WebDriverException as error:
        detail = (error.msg or str(error)).strip().splitlines()[0]
        return None, f"no usable Chrome on this machine: {detail}"
