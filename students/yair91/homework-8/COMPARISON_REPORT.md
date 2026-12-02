# Selenium and Playwright on the same application

Every number below comes from a run of the suites in this folder against
<https://todomvc.com/examples/react/dist/>, on the same machine and in the same
session. Nothing here is quoted from documentation.

**Machine**: MacBook, macOS 15.6.1 (arm64, 8 cores), Python 3.9.6, Node 22.17.0.
**Versions**: Selenium 4.36.0 with Chrome for Testing 158, Playwright 1.63.0
with its bundled Chromium 153. Both run headless.
**Suite sizes**: Selenium 20 tests, Playwright 22 tests, behave 9 scenarios
(43 steps). The two extra Playwright tests are the visual regression pair,
which has no Selenium counterpart.

## 1. Execution time

Three consecutive runs of each suite, wall clock, measured around the whole
command. Playwright is listed twice because it parallelises by default and
Selenium does not; `--workers=1` is the honest like-for-like figure.

| Metric | Selenium | Playwright, 1 worker | Playwright, default (4 workers) |
| --- | --- | --- | --- |
| Run 1 | 7.44 s | 9.07 s | 3.92 s |
| Run 2 | 6.33 s | 8.50 s | 4.02 s |
| Run 3 | 6.35 s | 8.57 s | 3.96 s |
| Average | 6.71 s | 8.71 s | 3.97 s |
| Tests | 20 | 22 | 22 |
| Average per test | 0.34 s | 0.40 s | 0.18 s |
| Spread (max − min) | 1.11 s | 0.57 s | 0.10 s |

Serially, Selenium was the faster of the two here, by about 60 ms per test.
The reason is the shape of the suites, not the protocol: the Selenium suite
shares one browser for all 20 tests and only reloads the page between them,
while Playwright builds a fresh browser context per test. The cost comes back
with interest as soon as parallelism is allowed, where Playwright finishes in
roughly 59 % of the Selenium time with no change to the tests.

The behave suite, which drives the same Selenium page objects, runs its nine
scenarios in 3.25 s to 3.31 s.

### Setup time

| Step | Selenium | Playwright |
| --- | --- | --- |
| Create a virtual environment and install the runner | 6.9 s (`python -m venv` + `pip install selenium pytest`) | 1.8 s (`npm install -D @playwright/test`) |
| Resolve the browser, caches already populated | 1.2 s, inside the first `webdriver.Chrome()` call | 0.6 s, `npx playwright install chromium` |
| First run on a clean machine | downloads Chrome for Testing by itself, no extra command | needs `npx playwright install chromium` before the first run, which fails with a readable message if it is forgotten |

Selenium Manager made the Selenium side work with no browser installed on this
machine and no chromedriver on `PATH`, which was the single biggest surprise of
the exercise. Playwright is explicit instead: the browser is a separate install
step, but it is pinned to the library version, so two machines on the same
`package-lock.json` run the same Chromium.

### Per-operation timings

From `results/performance-selenium-operations.md` and
`results/performance-playwright-operations.md`, both over a list of ten items.

| Operation | Selenium | Playwright |
| --- | --- | --- |
| Add ten items one by one | 274.5 ms (27.5 ms each) | 244.0 ms (24.4 ms each) |
| Toggle all | 282.4 ms | 36.0 ms |
| Switch to the Completed filter | 44.6 ms | 80.0 ms |
| Clear completed | 24.8 ms | 36.0 ms |

The toggle-all row is the interesting one, and it is not about speed of the
browser. `WebDriverWait` polls its condition every 500 ms by default, so any
state that is not ready at the first check costs most of half a second;
Playwright's auto-waiting reacts to the DOM change instead of asking again on a
timer. Where the state happens to be ready immediately, the two are within
tens of milliseconds of each other and the ordering flips run to run.

Page load, Navigation Timing `loadEventEnd` measured by the browser itself:
9.8 ms on a repeat navigation with Selenium, 18.2 ms on a repeat navigation
with Playwright, 141.7 ms for the first navigation in a fresh Playwright
context. The application is 237 KB of JavaScript served from a CDN, so the
differences are cache effects, not framework effects.

## 2. Code comparison

Code lines only: blank lines, comments, docstrings and JSDoc blocks are not
counted.

| Part | Selenium | Playwright |
| --- | --- | --- |
| Page objects | 151 lines (`todo_page.py` + `todo_footer.py`) | 113 lines (`TodoPage.js` + `TodoFooter.js`) |
| CRUD and filter tests | 104 lines | 156 lines |
| Fixtures, config and support | 98 lines | 72 lines |
| Explicit waits written by hand | 20 | 4 |

The page objects are where the difference in effort shows. Twenty hand-written
`WebDriverWait` calls against four `waitFor` calls is the whole story of this
homework: in Selenium every method that changes the list has to say what it
waits for afterwards, because the next statement would otherwise read a DOM
that has not been re-rendered yet. The Playwright page object only waits in
`addTodo`, `deleteTodo` and `openEditor`, and only because those are followed
by a one-shot read; everything else is left to the web-first assertions in the
tests, which retry by themselves.

The Playwright tests are longer than the Selenium ones for two reasons that
have nothing to do with the library being worse: `await` on every call, and
four `describe` blocks each with their own `beforeEach`, where pytest declares
one fixture in `conftest.py` and reuses it everywhere.

Three concrete places where the same requirement cost different amounts:

| Requirement | Selenium | Playwright |
| --- | --- | --- |
| Replace the text in the inline editor | `WebElement.clear()` makes React re-render the item and the reference goes stale, and a select-all shortcut needs a different modifier per platform, so the field is emptied with `End` plus one `BACKSPACE` per character | `locator.fill(newText)` |
| Click the delete button, which CSS only shows on hover | hover with `ActionChains`, then wait for the button to be clickable, then click | `hover()` then `click()`; the extra hover is needed because the visibility check runs before the click would move the pointer |
| Click the toggle-all control | the checkbox is reported as not displayed, and clicking the label is refused because the checkbox intercepts the point, so the click is sent through `ActionChains` | the checkbox is clickable directly |

## 3. Developer experience

| Aspect | Selenium | Playwright | Notes |
| --- | --- | --- | --- |
| Setup difficulty | low | low | Selenium Manager found and downloaded a browser with no help; Playwright needs one extra command but pins the browser to the library |
| Auto-waiting | none for state, only for element lookup | built in for actions and assertions | the 20-against-4 wait count above |
| Debugging | read the exception and the stack | the call log in the failure already lists every retry and why it failed, plus a trace file | the toggle-all failure told me which element intercepted the click, which Selenium also did, but Playwright kept the 58 retry attempts in the log |
| Documentation quality | complete and precise, organised by API | task oriented, with the answer usually in the first page found | both were enough; Playwright's locator pages matched what I was trying to do more often |
| Error messages | useful, but a `TimeoutException` with an empty message when a lambda condition never becomes true | always names the locator, the expectation and the actual value | the empty-message timeout cost me the most time in this homework |
| IDE support | type hints on the public API, completion works | JSDoc `import('@playwright/test').Page` annotations give completion in a plain `.js` file | comparable once the annotations are written |
| Test isolation | one shared browser, page reloaded between tests | one browser context per test, free | the Selenium version is a decision I had to make and justify; Playwright's is the default |
| Parallelism | would need `pytest-xdist` and a driver per worker | `fullyParallel: true`, one line | measured above |

### Flakiness

Three consecutive runs of each suite, retries disabled on both sides
(`retries: 0` in `playwright.config.js`, no rerun plugin for pytest):

| Suite | Runs | Passes | Failures | Flaky |
| --- | --- | --- | --- | --- |
| Selenium, 20 tests | 3 | 60 | 0 | 0 |
| Playwright, 22 tests | 6 (3 serial, 3 parallel) | 132 | 0 | 0 |
| behave, 9 scenarios | 3 | 27 | 0 | 0 |

Neither suite is flaky now, but they got there differently. The Playwright
suite was stable from the first run that passed. The Selenium suite needed
three defects of my own fixing first, each of which would have been an
intermittent failure if the waits had been looser:

- `toggle_todo` waited for the item to change class, which never happens when
  the item is filtered out of the view by the toggle itself;
- `get_visible_todos` was built on a wait, so an empty list, which is a correct
  answer, timed out after ten seconds;
- the delete button is hidden until the row is hovered, so the first version
  clicked an element that was not there yet.

The honest summary is that Selenium let me write three race conditions and
Playwright did not offer me the chance.

## 4. Recommendations

**When I would choose Selenium.** When the target is a browser Playwright does
not drive, or a real installed browser on a real operating system rather than a
bundled build; when the team already has a Selenium Grid; when the tests must
be written in a language Playwright does not support well; and when the
application is a conventional, server-rendered one, where the extra waiting
machinery is mostly idle anyway. Selenium Manager also removed the one thing I
expected to be painful, so "hard to install" is no longer a reason to avoid it.

**When I would choose Playwright.** For a new suite against a single-page
application, which is this case. The auto-waiting removes a whole category of
defect that I demonstrably write; parallelism and per-test isolation are free;
and the failure output is good enough that I did not open a debugger once.

**What I learned.**

1. Auto-waiting is not a convenience, it is a correctness feature. Every one of
   my own bugs in this homework was a wait I wrote for the wrong condition.
2. The 500 ms default poll of `WebDriverWait` is visible in the numbers. It is
   worth knowing before blaming the browser for a slow suite.
3. The application under test deviates from the TodoMVC specification: Escape
   does not cancel an edit. I only found that because a test failed on it, and
   the bundle confirmed there is no handler for the key. A test suite written
   from the specification alone would have been wrong about the application.
4. Measuring instead of assuming changed two of my conclusions. I expected
   Playwright to be faster test for test, and serially it was not; I expected
   installing Selenium to be the hard part, and it was the easy part.
5. The same page objects serve pytest and behave without a line of
   duplication, which is the practical argument for the pattern.

## Appendix: where the numbers come from

| Figure | File |
| --- | --- |
| Selenium run, 20 passed | `results/selenium-run.txt` |
| Playwright run, 22 passed | `results/playwright-run.txt` |
| behave run, 9 scenarios | `results/behave-run.txt` |
| Page load timings | `results/performance-selenium-page-load.md`, `results/performance-playwright-page-load.md` |
| Operation timings | `results/performance-selenium-operations.md`, `results/performance-playwright-operations.md` |
| Visual comparison | `results/visual-round-trip.md`, `results/visual-baseline.md` |

Wall clock run times and setup times were taken with a shell timer around the
commands and are reported to the precision measured.
