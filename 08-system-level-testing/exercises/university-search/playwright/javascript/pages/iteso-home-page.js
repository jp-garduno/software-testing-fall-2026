// Home page of ITESO.
const { BasePage } = require("./base-page");
const { GoogleCseResultsPage } = require("./google-cse-results-page");

/** https://www.iteso.mx: the magnifier in the header opens a search box. */
class ItesoHomePage extends BasePage {
  static URL = "https://www.iteso.mx";

  static SEARCH_ICON = "#icon-search:visible";

  static SEARCH_BOX = "#ipt-search";

  /** Searches the term and returns the results page. */
  async search(term) {
    await this.page.locator(ItesoHomePage.SEARCH_ICON).first().click();
    const box = this.page.locator(ItesoHomePage.SEARCH_BOX);
    await box.fill(term);
    await box.press("Enter");
    await this.page.waitForURL(/\/search\?/);
    return new GoogleCseResultsPage(this.page);
  }
}

module.exports = { ItesoHomePage };
