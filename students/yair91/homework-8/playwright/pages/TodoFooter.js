/**
 * Page object for the footer of the TodoMVC application: counter and filters.
 *
 * The locators are exposed so a test can assert on them and let Playwright
 * retry the assertion; the methods only interact with the page.
 */
class TodoFooter {
  /** @param {import('@playwright/test').Page} page */
  constructor(page) {
    this.page = page;
    this.counter = page.locator('span.todo-count');
    this.allFilter = page.locator("ul.filters a[href='#/']");
    this.activeFilter = page.locator("ul.filters a[href='#/active']");
    this.completedFilter = page.locator("ul.filters a[href='#/completed']");
    this.selectedFilter = page.locator('ul.filters a.selected');
    this.clearCompletedButton = page.locator('button.clear-completed');
  }

  /**
   * Read the number of items the footer reports as still to do.
   *
   * @returns {Promise<number>} the figure in front of "items left"
   */
  async getActiveCount() {
    const text = await this.counter.textContent();
    return Number.parseInt(text.trim().split(' ')[0], 10);
  }

  /** Show every item. */
  async filterAll() {
    await this.allFilter.click();
  }

  /** Show only the items that are not completed. */
  async filterActive() {
    await this.activeFilter.click();
  }

  /** Show only the items that are completed. */
  async filterCompleted() {
    await this.completedFilter.click();
  }

  /** Press the button that removes every completed item. */
  async clearCompleted() {
    await this.clearCompletedButton.click();
  }
}

module.exports = { TodoFooter };
