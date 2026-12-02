const { defineConfig, devices } = require('@playwright/test');

/**
 * Retries stay at zero on purpose: the comparison report measures how often
 * each framework needs a second attempt, and a retry would hide that.
 */
module.exports = defineConfig({
  testDir: './tests',
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  retries: 0,
  reporter: [['list'], ['html', { open: 'never' }]],
  outputDir: './test-results',
  use: {
    ...devices['Desktop Chrome'],
    baseURL: 'https://todomvc.com/examples/react/dist/',
    viewport: { width: 1280, height: 900 },
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium' }],
});
