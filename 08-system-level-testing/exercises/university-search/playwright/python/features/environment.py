"""Behave hooks: one browser for the whole run, a fresh browser context per scenario."""

import os

from playwright.sync_api import sync_playwright


def before_all(context):
    """Starts Chromium once. Set HEADLESS=0 to watch the browser."""
    context.playwright = sync_playwright().start()
    context.browser = context.playwright.chromium.launch(
        headless=os.environ.get("HEADLESS", "1") != "0"
    )


def before_scenario(context, scenario):  # pylint: disable=unused-argument
    """Opens a new context (like a new incognito window: no cookies, no cache) and a tab."""
    context.browser_context = context.browser.new_context(
        viewport={"width": 1920, "height": 1080}
    )
    context.page = context.browser_context.new_page()


def after_scenario(context, scenario):  # pylint: disable=unused-argument
    """Closes the context of the scenario, even when it failed."""
    context.browser_context.close()


def after_all(context):
    """Closes the browser and stops Playwright."""
    context.browser.close()
    context.playwright.stop()
