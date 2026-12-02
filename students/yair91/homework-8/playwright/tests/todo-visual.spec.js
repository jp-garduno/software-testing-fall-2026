const { test, expect } = require('@playwright/test');
const { TodoPage } = require('../pages/TodoPage');
const { screenshotPath, writeTable } = require('../support/artifacts');
const { comparePng, readBaseline, writeBaseline, baselinePath } = require('../support/visual');

const SHOT_OPTIONS = { animations: 'disabled', caret: 'hide' };
const ROUND_TRIP_TOLERANCE = 0.0005;
const BASELINE_TOLERANCE = 0.005;

test.describe('Visual regression', () => {
  test('empty list add and delete round trip renders the same pixels', async ({ page }) => {
    // Arrange
    const todoPage = new TodoPage(page);
    await todoPage.reset();
    const before = await page.screenshot(SHOT_OPTIONS);

    // Act: the focus goes back to the header field, where the page load left
    // it, so that the comparison is about the list and not about a focus ring
    await todoPage.addTodo('Temporary task');
    await todoPage.deleteTodo(0);
    await expect(todoPage.todoItems).toHaveCount(0);
    await todoPage.focusNewTodoField();
    const after = await page.screenshot(SHOT_OPTIONS);

    // Assert
    const result = comparePng(before, after, screenshotPath('diff-empty-list-round-trip'));
    expect(result.sameSize).toBe(true);
    expect(result.ratio).toBeLessThan(ROUND_TRIP_TOLERANCE);
    writeTable('visual-round-trip.md', ['Comparison', 'Different pixels', 'Total pixels', 'Ratio'], [
      ['Empty list before and after an add plus delete', result.differentPixels, result.totalPixels,
        result.ratio.toFixed(6)],
    ]);
  });

  test('three item list matches the committed baseline', async ({ page }) => {
    // Arrange
    const todoPage = new TodoPage(page);
    await todoPage.reset();
    await todoPage.addTodos(['Write report', 'Review pull request', 'Deploy to staging']);
    await todoPage.toggleTodo(1);
    await expect(todoPage.completedItems).toHaveCount(1);

    // Act
    const current = await page.screenshot(SHOT_OPTIONS);
    const baseline = readBaseline('three-item-list');

    // Assert
    if (!baseline) {
      writeBaseline('three-item-list', current);
      test.skip(true, `no baseline for ${process.platform} yet, one was written to ${baselinePath('three-item-list')}`);
    }
    const result = comparePng(baseline, current, screenshotPath('diff-three-item-list'));
    expect(result.sameSize).toBe(true);
    expect(result.ratio).toBeLessThan(BASELINE_TOLERANCE);
    writeTable('visual-baseline.md', ['Comparison', 'Different pixels', 'Total pixels', 'Ratio'], [
      [`Three item list against the ${process.platform} baseline`, result.differentPixels, result.totalPixels,
        result.ratio.toFixed(6)],
    ]);
  });
});
