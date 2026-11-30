// Home page of ITESO.
const { By, Key } = require("selenium-webdriver");
const { BasePage } = require("./base-page");
const { GoogleCseResultsPage } = require("./google-cse-results-page");

/** https://www.iteso.mx: the magnifier in the header opens a search box. */
class ItesoHomePage extends BasePage {
  static URL = "https://www.iteso.mx";

  static SEARCH_ICON = By.id("icon-search");

  static SEARCH_BOX = By.id("ipt-search");

  /** Opens the home page. */
  async open() {
    await this.driver.get(ItesoHomePage.URL);
  }

  /** Searches the term and returns the results page. */
  async search(term) {
    await (await this.visible(ItesoHomePage.SEARCH_ICON)).click();
    const box = await this.visible(ItesoHomePage.SEARCH_BOX);
    await box.sendKeys(term, Key.RETURN);
    await this.waitForUrl("/search?");
    return new GoogleCseResultsPage(this.driver);
  }
}

module.exports = { ItesoHomePage };
