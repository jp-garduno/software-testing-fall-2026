# Homework 8: End-to-End Test Automation

End-to-end tests for the TodoMVC React application, written twice: once with
Selenium and pytest, once with Playwright. The same page objects also back a
behave feature file.

**Author**: Emmanuel Arias (`yair91`) · Module 8 · Fall 2026

## Results

```
Selenium     20 passed in 6.33 s
Playwright   22 passed in 3.3 s   (4 workers; 8.6 s with --workers=1)
behave        9 scenarios, 43 steps passed in 1.8 s
Pylint       10.00/10
ESLint       0 errors, 0 warnings
```

Full output of each run is committed under [`results/`](results).

| Part | Deliverable | Tests |
| --- | --- | --- |
| 1 · Selenium | `selenium/pages/`, `selenium/tests/` | 20 |
| 2 · Playwright | `playwright/pages/`, `playwright/tests/` | 22 |
| 3 · BDD | `features/todo.feature`, `features/steps/` | 9 scenarios |
| 4 · Comparison | [`COMPARISON_REPORT.md`](COMPARISON_REPORT.md) | - |
| Bonus A · Visual regression | `playwright/tests/todo-visual.spec.js` | 2 |
| Bonus C · Performance metrics | `selenium/tests/test_todo_performance.py`, `playwright/tests/todo-performance.spec.js` | 3 |

## Application under test

<https://todomvc.com/examples/react/dist/>

The assignment gives the address as `https://todomvc.com/examples/react/`, but
that path now answers **404**: the site moved every example under a `dist/`
folder. The suites use the address that works, which serves the same
application.

Two things about this build are worth knowing before reading the tests, because
both are deviations from the TodoMVC specification and both are covered by a
test that documents them:

1. **Nothing is persisted.** The list lives in memory only; neither local nor
   session storage is touched, so reloading the page empties the list. That is
   what makes test isolation cheap here: `reset()` just loads the page again.
2. **Escape does not cancel an edit.** Reading `app.bundle.js` shows that the
   editor only handles `Enter` and `blur`, and both of them *save*. There is no
   handler for `Escape` at all, so the editor stays open and the draft stays in
   it. The cancel-edit requirement is therefore covered by two tests: one
   asserting that the editor stays open after `Escape`, and one asserting that
   an unsubmitted draft never reaches the item.

## Layout

```
homework-8/
├── selenium/
│   ├── conftest.py                  fixtures: shared browser, empty list per test
│   ├── pages/
│   │   ├── todo_page.py             header field and item list
│   │   └── todo_footer.py           counter, filters, clear completed
│   ├── support/
│   │   ├── browser.py               Chrome start-up and the skip checks
│   │   ├── artifacts.py             screenshots and result tables
│   │   └── metrics.py               timing helpers
│   ├── tests/
│   │   ├── test_todo_crud.py        create, complete, delete, edit
│   │   ├── test_todo_filter.py      the three filters and the counter
│   │   └── test_todo_performance.py bonus C
│   └── requirements.txt
├── playwright/
│   ├── playwright.config.js
│   ├── pages/
│   │   ├── TodoPage.js
│   │   └── TodoFooter.js
│   ├── support/
│   │   ├── artifacts.js
│   │   └── visual.js                pixel comparison for bonus A
│   ├── tests/
│   │   ├── todo-crud.spec.js
│   │   ├── todo-filter.spec.js
│   │   ├── todo-performance.spec.js bonus C
│   │   └── todo-visual.spec.js      bonus A
│   └── package.json
├── features/
│   ├── todo.feature
│   ├── environment.py               behave hooks
│   └── steps/
│       └── todo_steps.py
├── screenshots/                     taken by the tests
├── results/                         run output and measurements
├── COMPARISON_REPORT.md
├── pytest.ini
├── requirements.txt
└── README.md
```

## Page Object Model

Every CSS selector of the application is declared in one of the four page
object classes. No test, step definition or fixture contains a locator, and no
page object contains an assertion:

| Layer | Holds | Does not hold |
| --- | --- | --- |
| `pages/` | locators, interactions, the waits an interaction needs | assertions |
| `tests/`, `features/steps/` | assertions, arrange-act-assert structure | locators |
| `support/` | browser start-up, screenshots, timing | both |

The footer is a class of its own because it is a separate part of the page with
its own behaviour, and a filter test has no business reaching into the list
locators.

## Running the tests

### Prerequisites

- Python 3.9 or newer (the course targets 3.11; nothing here needs it).
- Node 22 or newer for the Playwright suite.
- No browser has to be installed by hand. Selenium 4.6 and newer resolve the
  browser and the driver through Selenium Manager, which downloaded Chrome for
  Testing on the first run on this machine.

### Selenium and behave

```bash
cd students/yair91/homework-8
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

pytest -v                       # 20 tests
behave                          # 9 scenarios
```

`pytest.ini` puts `selenium/` on the import path, so the suite can be started
from this folder with no environment variable.

### Playwright

```bash
cd students/yair91/homework-8/playwright
npm install
npx playwright install chromium   # once per machine
npm test                          # 22 tests
npm run report                    # open the HTML report of the last run
```

Run it serially with `npx playwright test --workers=1`, or watch it with
`npm run test:headed`.

## Behaviour in continuous integration

The browser tests need two things the course runner cannot promise: a browser
and network access to todomvc.com. Instead of failing the pull request when
either is missing, the Python suite **skips with the reason printed**:

```
20 skipped
SKIPPED [1] selenium/tests/test_todo_filter.py:21: no usable Chrome on this
machine: Unable to obtain driver for chrome
SKIPPED [1] selenium/tests/test_todo_filter.py:21:
https://todomvc.com/examples/react/dist/ is not reachable from this machine:
<urlopen error [Errno 61] Connection refused>
```

The check lives in the session-scoped `driver` fixture in
`selenium/conftest.py`: it fetches the application over HTTP once, then tries
to start Chrome once, and calls `pytest.skip` with whatever went wrong. No test
is ever reported as passing without having asserted something; a skipped test
is reported as skipped. Both branches were verified on this machine, by
pointing the suite at a dead proxy and by pointing Selenium Manager at a
driver that does not exist.

There is deliberately **no `package.json` in this folder**, only in
`playwright/`. The submission validator runs `npm install && npm test` in any
submission directory that has one, on a runner with no Playwright browser, and
that would report a red check for an environment problem. The course grading
workflow looks for `playwright/playwright.config.js` instead, installs the
browsers for the version pinned in `playwright/package-lock.json` and runs the
suite there, which is where it belongs.

## Screenshots

`screenshots/` is written by the tests themselves, not by hand:

- `screenshots/selenium/` and `screenshots/playwright/` hold the same eight
  states captured by both suites: three items created, an item completed, the
  list before and after clearing the completed items, an edited item, and each
  of the three filters.
- `screenshots/behave/` holds the final state of each of the nine scenarios,
  taken in the `after_scenario` hook.
- `screenshots/baseline/` holds the reference image for the visual regression
  test, named per platform because the same page rasterises differently on
  macOS and on Linux. When no baseline exists for the platform in use, the test
  writes one and skips with that reason rather than failing.

## Bonus options

**A · Visual regression** (`playwright/tests/todo-visual.spec.js`). Screenshots
are compared pixel by pixel with `pixelmatch`, and a difference image is
written to `screenshots/playwright/` whenever two images disagree. Two
comparisons: an empty list before and after an add-plus-delete round trip, and
a three item list against the committed baseline. Both reported 0 different
pixels out of 1 152 000 in the committed run. The round trip test restores the
keyboard focus to the header field before the second screenshot, because the
first version of it failed on exactly that: 0.27 % of the pixels differed, all
of them in the focus ring of the input.

**C · Performance metrics** (`test_todo_performance.py` and
`todo-performance.spec.js`). Page load is read from the browser's own
Navigation Timing entry, and the add, toggle-all, filter and clear operations
are timed over a list of ten items. The results are written to `results/` and
are the figures quoted in the comparison report.

Cross-browser testing and a dedicated CI workflow were left out: the course
workflows under `.github/` are not mine to change, and the comparison report
needed measurements from one browser on one machine to be meaningful.

## Self-assessment

| Requirement | Where |
| --- | --- |
| Create single task, multiple tasks, task appears in list | `TestTaskCreation` |
| Mark complete, unmark, complete multiple | `TestTaskCompletion` |
| Delete single, delete completed, clear all completed | `TestTaskDeletion` |
| View all, active only, completed only | `test_todo_filter.py` |
| Edit text, cancel edit, save edited task | `TestTaskEditing` |
| Same scenarios in Playwright | `todo-crud.spec.js`, `todo-filter.spec.js` |
| Feature file and step definitions | `features/` |
| Execution time, code and experience comparison | `COMPARISON_REPORT.md` |
| Explicit waits in Selenium, no `sleep` call anywhere | `WebDriverWait` in the page objects |
| Independent tests | each test opens the application again |
