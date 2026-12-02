"""Timing helpers used by the performance tests (bonus option C)."""

import time
from typing import Callable

from selenium.webdriver.chrome.webdriver import WebDriver

NAVIGATION_TIMING = (
    "var entries = performance.getEntriesByType('navigation');"
    "if (!entries.length) { return 0; }"
    "return entries[0].loadEventEnd - entries[0].startTime;"
)


def page_load_ms(driver: WebDriver) -> float:
    """Return how long the current document took to load, from the browser's own timing.

    This is the Navigation Timing figure the browser records, not a wall-clock
    measurement taken from the test, so it excludes the WebDriver round trips.
    """
    return float(driver.execute_script(NAVIGATION_TIMING))


def elapsed_ms(action: Callable[[], None]) -> float:
    """Run `action` and return how many milliseconds it took."""
    started = time.perf_counter()
    action()
    return (time.perf_counter() - started) * 1000
