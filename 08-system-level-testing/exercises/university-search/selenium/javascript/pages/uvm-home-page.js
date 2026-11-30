// Home page of UVM.
const { By, Key } = require("selenium-webdriver");
const { BasePage, TIMEOUT } = require("./base-page");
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

  static SEARCH_ICON = By.id("icon-search"); // old header only

  static SEARCH_BOX = By.id("buscartxt"); // both headers

  /** Opens the home page. */
  async open() {
    await this.driver.get(UvmHomePage.URL);
  }

  /** Searches the term and returns the page object of the results page the site opened. */
  async search(term) {
    let box = await this.driver.wait(
      async () =>
        (await this.firstVisible(UvmHomePage.SEARCH_BOX)) ??
        this.firstVisible(UvmHomePage.SEARCH_ICON),
      TIMEOUT,
      "neither the search box nor the magnifier is visible",
    );
    if ((await box.getAttribute("id")) !== "buscartxt") {
      // old header: open the box first
      await box.click();
      box = await this.visible(UvmHomePage.SEARCH_BOX);
    }
    await box.sendKeys(term, Key.RETURN);
    const url = await this.waitForUrl("/buscar?", "/results?");
    if (url.includes("/buscar?")) {
      return new GoogleCseResultsPage(this.driver);
    }
    return new UvmResultsPage(this.driver);
  }
}

module.exports = { UvmHomePage };
