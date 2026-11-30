# Exercise: University Search (BDD + Selenium / Playwright + Page Object Model)

One exercise that puts together the topics of the module:

- **BDD**: the behavior is written in Gherkin, in a single `Scenario Outline`.
- **Browser automation**: a real browser drives three real websites, with **Selenium WebDriver** or with **Playwright**.
- **Page Object Model**: the steps never touch the browser library; every locator lives in a page object.

The same solution is written four times, so you can compare them file by file:

|                | Python (Behave)                                   | JavaScript (Cucumber-js)                         |
| -------------- | ------------------------------------------------- | ------------------------------------------------ |
| **Selenium**   | [selenium/python](./selenium/python/features)     | [selenium/javascript](./selenium/javascript)     |
| **Playwright** | [playwright/python](./playwright/python/features) | [playwright/javascript](./playwright/javascript) |

## Requirement

Search for three terms on the **home page** of three universities, and check that each search returns results:

| University                            | Terms                            |
| ------------------------------------- | -------------------------------- |
| [ITESO](https://www.iteso.mx)         | `carreras`, `becas`, `posgrados` |
| [Tec de Monterrey](https://tec.mx/es) | `carreras`, `becas`, `posgrados` |
| [UVM](https://uvm.mx)                 | `carreras`, `becas`, `posgrados` |

That is 9 scenarios from one outline:

```gherkin
Scenario Outline: Searching for "<term>" on the <university> home page
  Given I am on the "<university>" home page
  When I search for "<term>"
  Then the search results should be for "<term>"
  And I should see at least one result
```

## Structure

```text
university-search/
├── selenium/
│   ├── python/
│   │   └── features/
│   │       ├── university_search.feature        # same file in all four versions
│   │       ├── environment.py                   # hooks: open/close Chrome per scenario
│   │       ├── steps/university_search_steps.py
│   │       └── selenium_pages/
│   │           ├── base_page.py                 # explicit waits shared by all pages
│   │           ├── iteso_home_page.py
│   │           ├── tec_home_page.py
│   │           ├── uvm_home_page.py
│   │           ├── google_cse_results_page.py   # ITESO and old UVM header
│   │           └── uvm_results_page.py          # new UVM header
│   └── javascript/
│       ├── cucumber.js                          # Cucumber-js configuration
│       ├── features/
│       │   ├── university_search.feature
│       │   ├── support/hooks.js
│       │   └── step_definitions/university_search.steps.js
│       └── pages/                               # same classes as in Python
└── playwright/
    ├── python/                                  # same files, with playwright_pages/
    └── javascript/                              # same files as selenium/javascript
```

In Python the page objects are inside `features/` because Behave adds the `features/` folder to the import path, so `from selenium_pages... import ...` works without any setup. The packages have different names (`selenium_pages`, `playwright_pages`) because the course CI lints every Python file in one pylint run, and two packages with the same name would hide each other. In JavaScript, `pages/` sits next to `features/` and the steps use relative `require` paths.

The Playwright versions keep Behave and Cucumber-js as test runners, because the exercise is about BDD. Playwright is used as a library. Its own runners (`pytest-playwright`, `npx playwright test`) do not read `.feature` files.

## How to run

Each run takes about 2 minutes. The browser runs headless; set `HEADLESS=0` to watch it.

**Selenium** needs Google Chrome. Selenium Manager (part of Selenium 4) downloads the matching ChromeDriver on the first run.

```bash
pip install -r requirements.txt        # from the repository root: behave, selenium
npm install                            # from the repository root: @cucumber/cucumber, selenium-webdriver

cd 08-system-level-testing/exercises/university-search/selenium/python && behave
cd 08-system-level-testing/exercises/university-search/selenium/javascript && npx cucumber-js
```

**Playwright** uses its own Chromium build, downloaded once per Playwright version: Python and JavaScript each download their own.

```bash
pip install -r requirements.txt        # from the repository root: behave, playwright
playwright install chromium
npm install                            # from the repository root: @cucumber/cucumber, @playwright/test
npx playwright install chromium

cd 08-system-level-testing/exercises/university-search/playwright/python && behave
cd 08-system-level-testing/exercises/university-search/playwright/javascript && npx cucumber-js
```

> **Google CAPTCHA.** The ITESO results (and UVM with its old header) come from Google Custom Search. After many automated searches from one network, for example a whole class in the same lab, Google shows an "I'm not a robot" CAPTCHA instead of the results. The scenarios then fail with the message `Google showed a CAPTCHA instead of the results`. This is not a bug in your code: wait a while, or run from another network. Tests against real websites depend on things you do not control.

## What each home page does

The three search boxes look alike, but they behave differently. Hiding those differences is the job of the page objects:

| Site  | How you search                                                 | Where the results are                                                                |
| ----- | -------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| ITESO | Click the magnifier, type, press Enter                         | New page `iteso.mx/web/iteso/search?q=...`, built with Google Custom Search          |
| Tec   | Click the magnifier, type                                      | **Same page**: the results appear as suggestions under the box. Enter does nothing   |
| UVM   | Depends on the header the site serves (see below), press Enter | `estudia.uvm.mx/results?term=...` (new header) or `uvm.mx/buscar?q=...` (old header) |

UVM serves **two different headers**: sometimes the search box is visible, sometimes it is hidden behind a magnifier. `UvmHomePage.search()` handles both, and it returns the page object of the results page the site actually opened. The step definitions do not know any of this: they only call `search()`, `query()` and `result_titles()`.

## Selenium vs Playwright

The feature file and the step definitions are **the same** in both libraries: the only changes in the steps are `context.driver` → `context.page` (`this.driver` → `this.page`) and the name of the Python package they import. Everything that changes is in the hooks and in the page objects.

| Topic                        | Selenium                                                             | Playwright                                                              |
| ---------------------------- | -------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| Waiting                      | explicit: `BasePage.visible()` wraps `WebDriverWait` / `driver.wait` | automatic: every action waits for the element to be visible and enabled |
| Hidden copies of an element  | loop over `find_elements()` and keep the displayed one               | `:visible` in the selector: `"#icon-search:visible"`                    |
| Elements redrawn by the page | catch stale element errors and try again                             | nothing to do: a locator finds the element again on every action        |
| Locators                     | `(By.ID, "buscartxt")` / `By.id("buscartxt")`                        | strings: `"#buscartxt:visible"`                                         |
| "This or that" element       | a custom wait condition with `or`                                    | `box.or_(icon)` / `box.or(icon)`                                        |
| Waiting for a new page       | a custom condition on `current_url`                                  | `page.wait_for_url(regex)` / `page.waitForURL(regex)`                   |
| Typing                       | `send_keys()` types key by key                                       | `fill()` pastes the whole text; `press_sequentially()` types key by key |
| Browser per scenario         | a new Chrome each time (slow to start)                               | one browser for the run, a new **context** (clean profile) per scenario |
| `BasePage`                   | about 30 lines of wait helpers                                       | only `open()`                                                           |

## Python vs JavaScript

| Topic                 | Python (Behave)                                               | JavaScript (Cucumber-js)                                      |
| --------------------- | ------------------------------------------------------------- | ------------------------------------------------------------- |
| Step parameter        | `'I search for "{term}"'` (parse format)                      | `"I search for {string}"` (Cucumber expression)               |
| Shared state          | `context` object passed to every step                         | `this` (the World), so steps use `function`, not `=>`         |
| Hooks                 | `before_scenario` / `after_scenario` in `environment.py`      | `Before` / `After` in `support/hooks.js`                      |
| Run-wide hooks        | `before_all` / `after_all`, and `context` exists already      | `BeforeAll` / `AfterAll` have no World: use a module variable |
| Step timeout          | none by default                                               | 5 s by default: `setDefaultTimeout(60 * 1000)`                |
| Browser calls         | synchronous (Playwright: the `sync_api`)                      | every call returns a Promise: `await` everywhere              |
| Method names          | `snake_case`: `press_sequentially`, `or_` (`or` is a keyword) | `camelCase`: `pressSequentially`, `or`                        |
| Assertions            | `assert`                                                      | `node:assert/strict`                                          |
| Results page subclass | overrides class attributes                                    | overrides `static` fields, read with `this.constructor`       |

## Things to notice

1. **Visible elements only.** These sites repeat elements (a desktop and a mobile header) with the same `id`. The first match can be the hidden copy, and clicking it fails. Selenium needs `BasePage.visible()`; Playwright needs `:visible`.
2. **Waits, never `sleep`.** Every step waits for a condition: an element is visible, or the URL changed. Selenium writes those waits by hand; Playwright does most of them for you.
3. **Assertions stay in the steps.** The page objects return data (`query()`, `result_titles()`); the steps decide whether the data is right.
4. **Real websites change.** While this exercise was being written, UVM started serving a second header. Only `uvm_home_page.py` / `uvm-home-page.js` had to change, and the feature file and the steps stayed the same. That is the point of the Page Object Model, and switching from Selenium to Playwright proves it again.

## Try it yourself

- Add a fourth university to the `Examples` table and write its page object, with Selenium and with Playwright.
- Add a step that checks the first result contains the term, and find out which site fails it and why.
- Save a screenshot in `after_scenario` / `After` when a scenario fails (`driver.save_screenshot()` / `page.screenshot()`).
- Run the Playwright version with Firefox or WebKit: install the browser (`playwright install firefox`) and change one line in the hooks.
