// Home page of Tec de Monterrey.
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

  static SEARCH_ICON = ".menu-buscador:visible";

  static SEARCH_BOX = "input[data-drupal-selector='edit-search']:visible";

  static RESULT_TITLES =
    "ul.search-api-autocomplete-search .autocomplete-suggestion-label:visible";

  /** Types the term in the search box; the results appear on this same page. */
  async search(term) {
    await this.page.locator(TecHomePage.SEARCH_ICON).first().click();
    // fill() would paste the whole term at once; the suggestions only show
    // up when the term is typed key by key, like a person does.
    await this.page
      .locator(TecHomePage.SEARCH_BOX)
      .first()
      .pressSequentially(term);
    return this;
  }

  /** Returns the term in the search box. */
  async query() {
    return this.page.locator(TecHomePage.SEARCH_BOX).first().inputValue();
  }

  /** Returns the titles of the suggested results. */
  async resultTitles() {
    const titles = this.page.locator(TecHomePage.RESULT_TITLES);
    await titles.first().waitFor(); // allInnerTexts() does not wait, so wait for the first one
    return (await titles.allInnerTexts()).filter(Boolean);
  }
}

module.exports = { TecHomePage };
