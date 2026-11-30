"""Step definitions: they only talk to page objects, never to Playwright directly."""

# The Selenium and Playwright versions of this file are identical on purpose.
# pylint: disable=duplicate-code

from behave import given, then, when  # pylint: disable=no-name-in-module
from playwright_pages.iteso_home_page import ItesoHomePage
from playwright_pages.tec_home_page import TecHomePage
from playwright_pages.uvm_home_page import UvmHomePage

HOME_PAGES = {
    "ITESO": ItesoHomePage,
    "Tec": TecHomePage,
    "UVM": UvmHomePage,
}


@given('I am on the "{university}" home page')  # pylint: disable=not-callable
def open_home_page(context, university):
    """Opens the home page of the university."""
    context.home_page = HOME_PAGES[university](context.page)
    context.home_page.open()


@when('I search for "{term}"')  # pylint: disable=not-callable
def search(context, term):
    """Searches with the search box of the home page."""
    context.results = context.home_page.search(term)


@then('the search results should be for "{term}"')  # pylint: disable=not-callable
def verify_query(context, term):
    """Checks that the site searched for the term we typed."""
    assert (
        context.results.query() == term
    ), f"expected results for {term!r}, got {context.results.query()!r}"


@then("I should see at least one result")  # pylint: disable=not-callable
def verify_results(context):
    """Checks that the search returned results."""
    titles = context.results.result_titles()
    assert titles, "the search returned no results"
    print(f"{len(titles)} results, first: {titles[0]!r}")
