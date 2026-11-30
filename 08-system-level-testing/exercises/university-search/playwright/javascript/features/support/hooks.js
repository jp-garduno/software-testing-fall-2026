// Cucumber hooks: one browser for the whole run, a fresh browser context per scenario.
const {
  After,
  AfterAll,
  Before,
  BeforeAll,
  setDefaultTimeout,
} = require("@cucumber/cucumber");
const { chromium } = require("@playwright/test");

// Cucumber gives each step 5 seconds by default: too short to load a real website.
setDefaultTimeout(60 * 1000);

// BeforeAll has no World (`this`), so the browser lives in the module.
let browser;

/** Starts Chromium once. Set HEADLESS=0 to watch the browser. */
BeforeAll(async () => {
  browser = await chromium.launch({ headless: process.env.HEADLESS !== "0" });
});

/** Opens a new context (like a new incognito window: no cookies, no cache) and a tab. */
Before(async function openPage() {
  this.browserContext = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
  });
  this.page = await this.browserContext.newPage();
});

/** Closes the context of the scenario, even when it failed. */
After(async function closePage() {
  await this.browserContext?.close();
});

/** Closes the browser. */
AfterAll(async () => {
  await browser?.close();
});
