// Cucumber hooks: one fresh Chrome browser per scenario.
const { After, Before, setDefaultTimeout } = require("@cucumber/cucumber");
const { Builder } = require("selenium-webdriver");
const chrome = require("selenium-webdriver/chrome");

// Cucumber gives each step 5 seconds by default: too short to load a real website.
setDefaultTimeout(60 * 1000);

/** Starts Chrome before each scenario. Set HEADLESS=0 to watch the browser. */
Before(async function startBrowser() {
  const options = new chrome.Options();
  if (process.env.HEADLESS !== "0") {
    options.addArguments("--headless=new");
  }
  options.addArguments("--window-size=1920,1080");
  this.driver = await new Builder()
    .forBrowser("chrome")
    .setChromeOptions(options)
    .build();
});

/** Closes the browser, even when the scenario failed. */
After(async function closeBrowser() {
  await this.driver?.quit();
});
