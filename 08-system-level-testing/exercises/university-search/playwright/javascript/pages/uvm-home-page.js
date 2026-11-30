// Home page of UVM.
const { BasePage } = require("./base-page");
const { GoogleCseResultsPage } = require("./google-cse-results-page");
const { UvmResultsPage } = require("./uvm-results-page");

/**
 * https://uvm.mx: the site serves two headers, and the test must work with both.
 *
 * - New header: the search box is visible, and the results open in estudia.uvm.mx/results?term=...
 * - Old header: a magnifier opens the search box, and the results open in uvm.mx/buscar?q=...
 */
class UvmHomePage extends BasePage {
  static URL = "https://uvm.mx";

  static SEARCH_ICON = "#icon-search:visible"; // old header only

  static SEARCH_BOX = "#buscartxt:visible"; // both headers

  /** Searches the term and returns the page object of the results page the site opened. */
  async search(term) {
    const box = this.page.locator(UvmHomePage.SEARCH_BOX).first();
    const icon = this.page.locator(UvmHomePage.SEARCH_ICON).first();
    await box.or(icon).first().waitFor(); // whichever header the site served
    if (!(await box.isVisible())) {
      // old header: open the box first
      await icon.click();
    }
    await box.fill(term);
    await box.press("Enter");
    await this.page.waitForURL(/\/(buscar|results)\?/);
    if (this.page.url().includes("/buscar?")) {
      return new GoogleCseResultsPage(this.page);
    }
    return new UvmResultsPage(this.page);
  }
}

module.exports = { UvmHomePage };
