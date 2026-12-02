const { test, expect } = require('@playwright/test');
const { TodoPage } = require('../pages/TodoPage');
const { screenshotPath } = require('../support/artifacts');

/**
 * Open the application with three items, the second of them completed.
 *
 * @param {import('@playwright/test').Page} page the page under test
 * @returns {Promise<TodoPage>} the prepared page object
 */
async function mixedList(page) {
  const todoPage = new TodoPage(page);
  await todoPage.reset();
  await todoPage.addTodos(['Task 1', 'Task 2', 'Task 3']);
  await todoPage.toggleTodo(1);
  await expect(todoPage.completedItems).toHaveCount(1);
  return todoPage;
}

test.describe('Todo filtering', () => {
  test('filter all mixed list shows every item', async ({ page }) => {
    // Arrange
    const todoPage = await mixedList(page);

    // Act
    await todoPage.footer.filterAll();

    // Assert
    await expect(todoPage.todoLabels).toHaveText(['Task 1', 'Task 2', 'Task 3']);
    await expect(todoPage.footer.selectedFilter).toHaveText('All');
    await page.screenshot({ path: screenshotPath('06-filter-all') });
  });

  test('filter active mixed list shows only unfinished items', async ({ page }) => {
    // Arrange
    const todoPage = await mixedList(page);

    // Act
    await todoPage.footer.filterActive();

    // Assert
    await expect(todoPage.todoLabels).toHaveText(['Task 1', 'Task 3']);
    await expect(todoPage.footer.selectedFilter).toHaveText('Active');
    await page.screenshot({ path: screenshotPath('07-filter-active') });
  });

  test('filter completed mixed list shows only finished items', async ({ page }) => {
    // Arrange
    const todoPage = await mixedList(page);

    // Act
    await todoPage.footer.filterCompleted();

    // Assert
    await expect(todoPage.todoLabels).toHaveText(['Task 2']);
    await expect(todoPage.footer.selectedFilter).toHaveText('Completed');
    await page.screenshot({ path: screenshotPath('08-filter-completed') });
  });

  test('active count one of three completed reports two items left', async ({ page }) => {
    // Arrange
    const todoPage = await mixedList(page);

    // Assert
    expect(await todoPage.footer.getActiveCount()).toBe(2);
    await expect(todoPage.footer.counter).toHaveText('2 items left!');
  });

  test('filter active item completed while filtered disappears from the view', async ({ page }) => {
    // Arrange
    const todoPage = await mixedList(page);
    await todoPage.footer.filterActive();

    // Act
    await todoPage.toggleTodo(0);

    // Assert
    await expect(todoPage.todoLabels).toHaveText(['Task 3']);
  });

  test('clear completed list without completed items hides the button', async ({ page }) => {
    // Arrange
    const todoPage = new TodoPage(page);
    await todoPage.reset();
    await todoPage.addTodo('Only active task');

    // Assert
    await expect(todoPage.footer.clearCompletedButton).toBeHidden();
  });
});
