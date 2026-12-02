// Screenshots of the JMeter HTML dashboards (run once the reports exist; needs @playwright/test and a Chromium).
// Usage (from homework-9/):  NODE_PATH=<dir with node_modules> node scripts/screenshot_reports.js
// In non-GUI mode JMeter has no Aggregate Report window; the dashboard's "Statistics" table has the same columns
// (samples, average, min, max, percentiles, error %, throughput), so that table is what gets captured.
const path = require("path");
const { chromium } = require("@playwright/test");

const ROOT = path.resolve(__dirname, "..");
const TESTS = ["load", "stress", "spike"];

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({
    viewport: { width: 1500, height: 1100 },
  });
  for (const name of TESTS) {
    const report = `file://${ROOT}/results/${name}_test_report`;
    await page.goto(`${report}/index.html`);
    await page.waitForSelector("#statisticsTable tbody tr");
    await page.screenshot({
      path: `${ROOT}/screenshots/${name}_dashboard.png`,
    });
    await page
      .locator("#statisticsTable")
      .screenshot({ path: `${ROOT}/screenshots/${name}_statistics_table.png` });
    await page.goto(`${report}/content/pages/OverTime.html`);
    await page.waitForSelector("#flotResponseTimesOverTime canvas");
    await page.waitForTimeout(500);
    await page
      .locator("#flotResponseTimesOverTime")
      .screenshot({
        path: `${ROOT}/screenshots/${name}_response_times_over_time.png`,
      });
    console.log("captured", name);
  }
  await browser.close();
})();
