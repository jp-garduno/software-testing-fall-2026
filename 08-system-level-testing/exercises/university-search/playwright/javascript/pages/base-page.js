// Base class of the page objects.
//
// Much smaller than the Selenium one: Playwright waits by itself before every
// action, and the `:visible` pseudo-class skips the hidden copies of an element,
// so no wait helpers are needed.

class BasePage {
  static URL = "";

  /** @param {import("@playwright/test").Page} page */
  constructor(page) {
    this.page = page;
  }

  /** Opens the page, without waiting for every image and script to load. */
  async open() {
    await this.page.goto(this.constructor.URL, {
      waitUntil: "domcontentloaded",
    });
  }
}

module.exports = { BasePage };
