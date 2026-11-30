// Base class with the Selenium helpers every page object shares.
const TIMEOUT = 15 * 1000; // milliseconds

class BasePage {
  /** @param {import("selenium-webdriver").WebDriver} driver */
  constructor(driver) {
    this.driver = driver;
  }

  /**
   * Returns the visible elements of the locator right now.
   *
   * These sites repeat the same element (a desktop and a mobile header), so
   * findElement() alone can return a hidden copy that cannot be clicked. And
   * some headers are redrawn by JavaScript right after loading: an element
   * found a moment ago can go stale, so it is skipped and the wait tries again.
   */
  async visibleNow(locator) {
    const visible = [];
    for (const element of await this.driver.findElements(locator)) {
      try {
        if (await element.isDisplayed()) {
          visible.push(element);
        }
      } catch (error) {
        if (error.name !== "StaleElementReferenceError") {
          throw error;
        }
      }
    }
    return visible;
  }

  /** Returns the first visible element of the locator right now, or null. */
  async firstVisible(locator) {
    const [first] = await this.visibleNow(locator);
    return first ?? null;
  }

  /** Waits for the first visible element of the locator. */
  async visible(locator) {
    return this.driver.wait(
      () => this.firstVisible(locator),
      TIMEOUT,
      `no visible element for ${locator}`,
    );
  }

  /** Waits until at least one element of the locator is visible and returns all visible ones. */
  async allVisible(locator) {
    return this.driver.wait(
      async () => {
        const elements = await this.visibleNow(locator);
        return elements.length > 0 ? elements : null;
      },
      TIMEOUT,
      `no visible element for ${locator}`,
    );
  }

  /** Waits until the current URL contains one of the texts and returns the URL. */
  async waitForUrl(...texts) {
    return this.driver.wait(
      async () => {
        const url = await this.driver.getCurrentUrl();
        return texts.some((text) => url.includes(text)) ? url : null;
      },
      TIMEOUT,
      `the URL never contained ${texts.join(" or ")}`,
    );
  }
}

module.exports = { BasePage, TIMEOUT };
