"""Save screenshots of the JMeter HTML dashboards into screenshots/.

For every results/<test>_test_report/ it captures the dashboard (APDEX,
statistics and errors tables) and the response-time and throughput graph pages
with a headless Chromium.

Needs Playwright (in the repository's requirements.txt) and a browser:
    pip install playwright && playwright install chromium

Usage:
    python scripts/capture_report_screenshots.py [--test load|stress|spike|all]
"""

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

HOMEWORK_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = HOMEWORK_DIR / "results"
SCREENSHOTS_DIR = HOMEWORK_DIR / "screenshots"

# (page inside the report, element to capture, output suffix)
CAPTURES = [
    ("index.html", "#statisticsTable", "dashboard_statistics"),
    ("index.html", "#apdexTable", "dashboard_apdex"),
    (
        "content/pages/OverTime.html",
        "#bodyResponseTimeOverTime",
        "dashboard_response_times_over_time",
    ),
    (
        "content/pages/OverTime.html",
        "#bodyActiveThreadsOverTime",
        "dashboard_active_threads_over_time",
    ),
    (
        "content/pages/Throughput.html",
        "#bodyTransactionsPerSecond",
        "dashboard_transactions_per_second",
    ),
    (
        "content/pages/ResponseTimes.html",
        "#bodyResponseTimePercentiles",
        "dashboard_response_time_percentiles",
    ),
    (
        "content/pages/ResponseTimes.html",
        "#bodyTimeVsThreads",
        "dashboard_response_time_vs_threads",
    ),
]


def capture(test, browser):
    """Capture the configured elements of one report; returns the files written."""
    report = RESULTS_DIR / f"{test}_test_report"
    if not (report / "index.html").exists():
        print(f"{report.relative_to(HOMEWORK_DIR)} not found: skipped")
        return []
    written = []
    page = browser.new_page(
        viewport={"width": 1400, "height": 900}, device_scale_factor=1
    )
    for page_name, selector, suffix in CAPTURES:
        page.goto((report / page_name).as_uri())
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        element = page.query_selector(selector)
        if element is None:
            print(f"  {page_name}: {selector} not found")
            continue
        if not element.is_visible():
            # Collapsed graph panel: open it the way a user would, so the chart gets drawn
            page.click(f'[data-toggle="collapse"][href="{selector}"]')
            page.wait_for_timeout(1500)
        page.wait_for_timeout(1000)  # let the flot charts finish drawing
        panel = element.evaluate_handle("e => e.closest('.panel') || e").as_element()
        panel.scroll_into_view_if_needed()
        path = SCREENSHOTS_DIR / f"{test}_{suffix}.png"
        panel.screenshot(path=str(path), timeout=10000)
        written.append(path)
    page.close()
    print(f"{test}: {len(written)} screenshot(s)")
    return written


def main():
    """Capture the requested reports."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--test", choices=["load", "stress", "spike", "all"], default="all"
    )
    args = parser.parse_args()
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    tests = ["load", "stress", "spike"] if args.test == "all" else [args.test]
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for test in tests:
            capture(test, browser)
        browser.close()


if __name__ == "__main__":
    main()
