// Home page of Tec de Monterrey.
const { By } = require("selenium-webdriver");
const { BasePage } = require("./base-page");

/**
 * https://tec.mx/es: the magnifier opens a search box that lists the results as you type.
 *
 * Unlike ITESO and UVM, this search never leaves the home page (Enter and the
 * "Buscar" button do nothing), so the results are the suggestions shown under
 * the box, and the same object acts as the results page.
 */
class TecHomePage extends BasePage {
  static URL = "https://tec.mx/es";

  static SEARCH_ICON = By.css(".menu-buscador");

  static SEARCH_BOX = By.css("input[data-drupal-selector='edit-search']");

  static RESULT_TITLES = By.css(
    "ul.search-api-autocomplete-search .autocomplete-suggestion-label",
  );

  /** Opens the home page. */
  async open() {
    await this.driver.get(TecHomePage.URL);
  }

  /** Types the term in the search box; the results appear on this same page. */
  async search(term) {
    await (await this.visible(TecHomePage.SEARCH_ICON)).click();
    await (await this.visible(TecHomePage.SEARCH_BOX)).sendKeys(term);
    return this;
  }

  /** Returns the term in the search box. */
  async query() {
    return (await this.visible(TecHomePage.SEARCH_BOX)).getAttribute("value");
  }

  /** Returns the titles of the suggested results. */
  async resultTitles() {
    const elements = await this.allVisible(TecHomePage.RESULT_TITLES);
    const titles = await Promise.all(
      elements.map((element) => element.getText()),
    );
    return titles.filter(Boolean);
  }
}

module.exports = { TecHomePage };
