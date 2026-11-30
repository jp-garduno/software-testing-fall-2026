// Results page of the new UVM header (estudia.uvm.mx/results).
const { GoogleCseResultsPage } = require("./google-cse-results-page");

/** Same behavior as the Google results page: only the URL parameter and the locator change. */
class UvmResultsPage extends GoogleCseResultsPage {
  static QUERY_PARAMETER = "term";

  static RESULT_TITLES = "article.search-result a.search-result__title:visible";
}

module.exports = { UvmResultsPage };
