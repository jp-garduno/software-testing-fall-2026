"""Results page of the new UVM header (estudia.uvm.mx/results)."""

from .google_cse_results_page import GoogleCseResultsPage


class UvmResultsPage(GoogleCseResultsPage):
    """Same behavior as the Google results page: only the URL parameter and the locator change."""

    QUERY_PARAMETER = "term"
    RESULT_TITLES = "article.search-result a.search-result__title:visible"
