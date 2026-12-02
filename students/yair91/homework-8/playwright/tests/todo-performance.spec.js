const { test, expect } = require('@playwright/test');
const { TodoPage } = require('../pages/TodoPage');
const { writeTable } = require('../support/artifacts');

const BATCH_SIZE = 10;
const PAGE_LOAD_CEILING_MS = 15000;
const OPERATION_CEILING_MS = 30000;

/**
 * Run an action and report how long it took.
 *
 * @param {() => Promise<void>} action the work to time
 * @returns {Promise<number>} the duration in milliseconds
 */
async function elapsedMs(action) {
  const started = Date.now();
  await action();
  return Date.now() - started;
}

/**
 * Read the load time the browser recorded for the current document.
 *
 * @param {import('@playwright/test').Page} page the page under test
 * @returns {Promise<number>} loadEventEnd measured from the start of the navigation
 */
function readLoadMs(page) {
  return page.evaluate(() => {
    const [entry] = performance.getEntriesByType('navigation');
    return entry ? entry.loadEventEnd - entry.startTime : 0;
  });
}

test.describe('Performance measurements', () => {
  test('page load first and repeat navigation complete within the ceiling', async ({ page }) => {
    // Arrange: a test gets a fresh browser context, so the first navigation
    // has an empty cache and the second one does not
    const todoPage = new TodoPage(page);

    // Act
    await todoPage.goto();
    const firstMs = await readLoadMs(page);
    await todoPage.goto();
    const repeatMs = await readLoadMs(page);

    // Assert
    expect(Math.min(firstMs, repeatMs)).toBeGreaterThan(0);
    expect(Math.max(firstMs, repeatMs)).toBeLessThan(PAGE_LOAD_CEILING_MS);
    writeTable('performance-playwright-page-load.md', ['Measurement', 'Milliseconds'], [
      ['Navigation Timing loadEventEnd, first navigation in a fresh context', firstMs.toFixed(1)],
      ['Navigation Timing loadEventEnd, repeat navigation', repeatMs.toFixed(1)],
    ]);
  });

  test('list operations batch of ten items completes within the ceiling', async ({ page }) => {
    // Arrange
    const todoPage = new TodoPage(page);
    await todoPage.reset();
    const labels = Array.from({ length: BATCH_SIZE }, (unused, index) => `Task ${index + 1}`);

    // Act
    const addMs = await elapsedMs(() => todoPage.addTodos(labels));
    const toggleAllMs = await elapsedMs(async () => {
      await todoPage.toggleAll();
      await expect(todoPage.completedItems).toHaveCount(BATCH_SIZE);
    });
    const filterMs = await elapsedMs(async () => {
      await todoPage.footer.filterCompleted();
      await expect(todoPage.todoItems).toHaveCount(BATCH_SIZE);
    });
    const clearMs = await elapsedMs(async () => {
      await todoPage.footer.clearCompleted();
      await expect(todoPage.todoItems).toHaveCount(0);
    });

    // Assert
    expect(Math.max(addMs, toggleAllMs, filterMs, clearMs)).toBeLessThan(OPERATION_CEILING_MS);
    writeTable('performance-playwright-operations.md', ['Operation', 'Items', 'Total ms', 'Ms per item'], [
      ['Add items one by one', BATCH_SIZE, addMs.toFixed(1), (addMs / BATCH_SIZE).toFixed(1)],
      ['Toggle all', BATCH_SIZE, toggleAllMs.toFixed(1), '-'],
      ['Switch to the Completed filter', BATCH_SIZE, filterMs.toFixed(1), '-'],
      ['Clear completed', BATCH_SIZE, clearMs.toFixed(1), '-'],
    ]);
  });
});
