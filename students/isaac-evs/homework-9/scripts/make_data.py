"""Build data/post_data.csv (200 rows) for the CSV Data Set from the snapshot of the real data.

Each row is one "contributor" input: the post to update, the author id and a title/body to submit.
A fixed random seed keeps the file reproducible. Usage (from homework-9/): python scripts/make_data.py
"""

import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROWS = 200


def clean(text):
    """One line, no double quotes (the value is embedded in a JSON request body)."""
    return " ".join(text.replace('"', "'").replace("\\", "/").split())


def main():
    posts = json.loads((ROOT / "app" / "db.json").read_text(encoding="utf-8"))["posts"]
    rng = random.Random(2026)
    out = ROOT / "data" / "post_data.csv"
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, quoting=csv.QUOTE_ALL, lineterminator="\n")
        writer.writerow(["post_id", "user_id", "title", "body"])
        for _ in range(ROWS):
            post = rng.choice(posts)
            writer.writerow([post["id"], post["userId"], clean(post["title"]), clean(post["body"])])
    print(f"wrote {out.relative_to(ROOT)} ({ROWS} rows)")


if __name__ == "__main__":
    main()
