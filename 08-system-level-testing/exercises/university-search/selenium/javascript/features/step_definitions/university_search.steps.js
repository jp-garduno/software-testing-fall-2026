// Step definitions: they only talk to page objects, never to Selenium directly.
const assert = require("node:assert/strict");
const { Given, Then, When } = require("@cucumber/cucumber");
const { ItesoHomePage } = require("../../pages/iteso-home-page");
const { TecHomePage } = require("../../pages/tec-home-page");
const { UvmHomePage } = require("../../pages/uvm-home-page");

const HOME_PAGES = {
  ITESO: ItesoHomePage,
  Tec: TecHomePage,
  UVM: UvmHomePage,
};

Given(
  "I am on the {string} home page",
  async function openHomePage(university) {
    this.homePage = new HOME_PAGES[university](this.driver);
    await this.homePage.open();
  },
);

When("I search for {string}", async function search(term) {
  this.results = await this.homePage.search(term);
});

Then(
  "the search results should be for {string}",
  async function verifyQuery(term) {
    assert.equal(await this.results.query(), term);
  },
);

Then("I should see at least one result", async function verifyResults() {
  const titles = await this.results.resultTitles();
  assert.ok(titles.length > 0, "the search returned no results");
  this.log(`${titles.length} results, first: "${titles[0]}"`);
});
