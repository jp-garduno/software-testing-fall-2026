"""Behave hooks: one fresh Chrome browser per scenario."""

import os

from selenium import webdriver
from selenium.webdriver.chrome.options import Options


def before_scenario(context, scenario):  # pylint: disable=unused-argument
    """Starts Chrome before each scenario. Set HEADLESS=0 to watch the browser."""
    options = Options()
    if os.environ.get("HEADLESS", "1") != "0":
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    context.driver = webdriver.Chrome(options=options)  # pylint: disable=not-callable


def after_scenario(context, scenario):  # pylint: disable=unused-argument
    """Closes the browser, even when the scenario failed."""
    context.driver.quit()
