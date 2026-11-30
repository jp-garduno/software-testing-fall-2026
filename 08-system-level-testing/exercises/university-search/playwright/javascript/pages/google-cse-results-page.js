// Results page of the sites that use Google Custom Search (ITESO, and UVM with its old header).
const { BasePage } = require("./base-page");

const CAPTCHA_MESSAGE =
  "Google showed a CAPTCHA instead of the results: too many automated searches" +
  " from this network. Wait a while, or use another network, and run again.";

class GoogleCseResultsPage extends BasePage {
  static QUERY_PARAMETER = "q";

  static RESULT_TITLES = ".gsc-webResult.gsc-result a.gs-title:visible";

  static CAPTCHA = "iframe[src*='recaptcha']:visible";

  /** Returns the term the page searched for, read from the URL. */
  async query() {
    const url = new URL(this.page.url());
    return url.searchParams.get(this.constructor.QUERY_PARAMETER);
  }

  /** Returns the titles of the visible results of the first page. */
  async resultTitles() {
    const titles = this.page.locator(this.constructor.RESULT_TITLES);
    const captcha = this.page.locator(GoogleCseResultsPage.CAPTCHA);
    // After many automated searches from one network, Google shows a
    // CAPTCHA instead of the results: say so instead of timing out.
    await titles.or(captcha).first().waitFor();
    if (await captcha.count()) {
      throw new Error(CAPTCHA_MESSAGE);
    }
    return (await titles.allInnerTexts()).filter(Boolean);
  }
}

module.exports = { GoogleCseResultsPage };
