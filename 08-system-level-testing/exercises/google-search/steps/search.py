# -*- coding: utf-8 -*-

"""
System Test example using Behavior-Driven Development (BDD) with Behave (Gherkin) and Selenium.
"""

from behave import given, then, when  # pylint: disable=no-name-in-module
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


@given("I am on the Google homepage")  # pylint: disable=not-callable
def open_browser(context):
    """Opens Google in Chrome."""
    options = Options()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--headless=new")  # Run Chrome in headless mode
    options.add_argument("--window-size=1920,1080")
    context.driver = webdriver.Chrome(options=options)  # pylint: disable=not-callable
    # Headless Chrome reports "HeadlessChrome" in its user agent, which makes
    # Google redirect searches to its "unusual traffic" CAPTCHA page.
    user_agent = context.driver.execute_script("return navigator.userAgent")
    context.driver.execute_cdp_cmd(
        "Network.setUserAgentOverride",
        {"userAgent": user_agent.replace("HeadlessChrome", "Chrome")},
    )
    context.driver.get("https://www.google.com")


@when('I search for "{query}"')  # pylint: disable=not-callable
def search(context, query):
    """Searches something in Google."""
    search_box = context.driver.find_element("id", "ti6dpd")
    search_box.send_keys(query)
    search_box.send_keys(Keys.RETURN)
    delay = 5  # seconds
    wait = WebDriverWait(context.driver, delay)
    wait.until(EC.presence_of_element_located((By.ID, "rcnt")))


@then(  # pylint: disable=not-callable
    'the results page title should start with "{query}"'
)
def verify_results(context, query):
    """Prints the title of the Google search results page."""
    title = context.driver.title

    try:
        assert title.startswith(query) is True
    finally:
        context.driver.quit()
