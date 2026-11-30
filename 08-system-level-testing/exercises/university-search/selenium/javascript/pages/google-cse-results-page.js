// Results page of the sites that use Google Custom Search (ITESO, and UVM with its old header).
const { By } = require("selenium-webdriver");
const { BasePage, TIMEOUT } = require("./base-page");

const CAPTCHA_MESSAGE =
  "Google showed a CAPTCHA instead of the results: too many automated searches" +
  " from this network. Wait a while, or use another network, and run again.";

class GoogleCseResultsPage extends BasePage {
  static QUERY_PARAMETER = "q";

  static RESULT_TITLES = By.css(".gsc-webResult.gsc-result a.gs-title");

  static CAPTCHA = By.css("iframe[src*='recaptcha']");

  /** Returns the term the page searched for, read from the URL. */
  async query() {
    const url = new URL(await this.driver.getCurrentUrl());
    return url.searchParams.get(this.constructor.QUERY_PARAMETER);
  }

  /** Returns the titles of the visible results of the first page. */
  async resultTitles() {
    // After many automated searches from one network, Google shows a
    // CAPTCHA instead of the results: say so instead of timing out.
    await this.driver.wait(
      async () =>
        (await this.firstVisible(this.constructor.RESULT_TITLES)) ??
        this.firstVisible(GoogleCseResultsPage.CAPTCHA),
      TIMEOUT,
      `no visible element for ${this.constructor.RESULT_TITLES}`,
    );
    if (await this.firstVisible(GoogleCseResultsPage.CAPTCHA)) {
      throw new Error(CAPTCHA_MESSAGE);
    }
    const elements = await this.allVisible(this.constructor.RESULT_TITLES);
    const titles = await Promise.all(
      elements.map((element) => element.getText()),
    );
    return titles.filter(Boolean);
  }
}

module.exports = { GoogleCseResultsPage };
