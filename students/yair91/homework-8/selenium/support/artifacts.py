"""Where the Selenium run leaves its screenshots and measurements."""

from pathlib import Path
from typing import Iterable, Sequence

from selenium.webdriver.chrome.webdriver import WebDriver

HOMEWORK_ROOT = Path(__file__).resolve().parents[2]
SCREENSHOT_DIR = HOMEWORK_ROOT / "screenshots"
RESULTS_DIR = HOMEWORK_ROOT / "results"


def save_screenshot(driver: WebDriver, name: str, folder: str = "selenium") -> Path:
    """Write a PNG of the current page under `screenshots/<folder>/` and return its path."""
    target_dir = SCREENSHOT_DIR / folder
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{name}.png"
    driver.save_screenshot(str(target))
    return target


def write_table(name: str, headers: Sequence[str], rows: Iterable[Sequence[str]]) -> Path:
    """Write a markdown table under `results/` and return the file path."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    target = RESULTS_DIR / name
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    lines.extend("| " + " | ".join(str(cell) for cell in row) + " |" for row in rows)
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target
