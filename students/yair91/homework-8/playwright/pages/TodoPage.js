const { TodoFooter } = require('./TodoFooter');

const APP_URL = 'https://todomvc.com/examples/react/dist/';

/**
 * Page object for the TodoMVC React list: the header field and the item list.
 *
 * Every locator of the application lives here or in TodoFooter. The methods
 * interact; they never assert. Where an action is followed by a one-shot read
 * the method waits for the item it created or removed, and everything else is
 * left to the web-first assertions in the tests, which retry on their own.
 */
class TodoPage {
  /** @param {import('@playwright/test').Page} page */
  constructor(page) {
    this.page = page;
    this.url = APP_URL;
    this.newTodoInput = page.locator('input.new-todo');
    this.todoItems = page.locator('ul.todo-list li');
    this.todoLabels = page.locator('ul.todo-list li label');
    this.completedItems = page.locator('ul.todo-list li.completed');
    this.toggleAllCheckbox = page.locator('input.toggle-all');
    this.footer = new TodoFooter(page);
  }

  /** Open the application and wait until it accepts input. */
  async goto() {
    await this.page.goto(this.url);
    await this.newTodoInput.waitFor();
  }

  /**
   * Open the application with an empty list.
   *
   * This build keeps the list in memory only, so loading the page is all it
   * takes to isolate one test from the next.
   */
  async reset() {
    await this.goto();
  }

  /**
   * Return the item at a position, for a test to assert on.
   *
   * @param {number} index zero-based position in the list
   * @returns {import('@playwright/test').Locator} the list item
   */
  itemAt(index) {
    return this.todoItems.nth(index);
  }

  /**
   * Put the keyboard focus back on the header field.
   *
   * The field is focused when the page loads and loses the focus as soon as
   * the pointer goes to an item, which changes how the page looks.
   */
  async focusNewTodoField() {
    await this.newTodoInput.click();
  }

  /**
   * Type a text in the header field and submit it, without waiting for an item.
   *
   * @param {string} text the text to submit
   */
  async submitNewTodo(text) {
    await this.newTodoInput.fill(text);
    await this.newTodoInput.press('Enter');
  }

  /**
   * Add one item and wait until it is in the list.
   *
   * @param {string} text the text of the new item
   */
  async addTodo(text) {
    const expected = (await this.todoItems.count()) + 1;
    await this.submitNewTodo(text);
    await this.todoItems.nth(expected - 1).waitFor({ state: 'attached' });
  }

  /**
   * Add several items in the given order.
   *
   * @param {string[]} texts the texts to add
   */
  async addTodos(texts) {
    for (const text of texts) {
      await this.addTodo(text);
    }
  }

  /** @returns {Promise<number>} how many items the list currently shows */
  async getTodoCount() {
    return this.todoItems.count();
  }

  /** @returns {Promise<string[]>} the text of every item shown, in list order */
  async getVisibleTodos() {
    return this.todoLabels.allTextContents();
  }

  /**
   * Flip the completed state of one item.
   *
   * @param {number} index zero-based position in the list
   */
  async toggleTodo(index) {
    await this.itemAt(index).locator('input.toggle').click();
  }

  /**
   * Press the toggle-all control.
   *
   * The chevron the user sees is a label, but the checkbox it belongs to is
   * laid out on top of it and takes the pointer events, so the click goes to
   * the checkbox.
   */
  async toggleAll() {
    await this.toggleAllCheckbox.click();
  }

  /**
   * Report whether an item is marked as done.
   *
   * @param {number} index zero-based position in the list
   * @returns {Promise<boolean>} true when the item carries the completed class
   */
  async isTodoCompleted(index) {
    const classes = (await this.itemAt(index).getAttribute('class')) || '';
    return classes.includes('completed');
  }

  /**
   * Remove one item through its delete button.
   *
   * The button is only displayed while the pointer is over the item, and the
   * visibility check runs before the click would move the pointer there, so
   * the hover is a step of its own.
   *
   * @param {number} index zero-based position in the list
   */
  async deleteTodo(index) {
    const remaining = (await this.todoItems.count()) - 1;
    await this.itemAt(index).hover();
    await this.itemAt(index).locator('button.destroy').click();
    await this.todoItems.nth(remaining).waitFor({ state: 'detached' });
  }

  /**
   * Replace the text of one item and save the change.
   *
   * @param {number} index zero-based position in the list
   * @param {string} newText the text to store
   */
  async editTodo(index, newText) {
    const field = await this.openEditor(index);
    await field.fill(newText);
    await field.press('Enter');
  }

  /**
   * Open the editor of one item, type a draft and press Escape.
   *
   * Nothing is saved: the draft only lives in the editor until it is submitted.
   *
   * @param {number} index zero-based position in the list
   * @param {string} draft the text to type into the editor
   */
  async abandonEdit(index, draft) {
    const field = await this.openEditor(index);
    await field.press('End');
    await field.pressSequentially(draft);
    await field.press('Escape');
  }

  /**
   * Report whether an item has its inline editor open.
   *
   * @param {number} index zero-based position in the list
   * @returns {Promise<boolean>} true when the item carries the editing class
   */
  async isEditing(index) {
    const classes = (await this.itemAt(index).getAttribute('class')) || '';
    return classes.includes('editing');
  }

  /**
   * Double-click one item and return its editor field.
   *
   * @param {number} index zero-based position in the list
   * @returns {Promise<import('@playwright/test').Locator>} the editor field
   */
  async openEditor(index) {
    await this.itemAt(index).locator('label').dblclick();
    const field = this.itemAt(index).locator('input.edit');
    await field.waitFor();
    return field;
  }
}

module.exports = { TodoPage, APP_URL };
