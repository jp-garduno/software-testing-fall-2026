"""Generate the CSV test data used by the JMeter plans (jmeter/data/posts.csv).

Each row is one "author" action: the post the virtual user edits (an id that
exists in JSONPlaceholder, 1-100), its real owner (posts 1-10 belong to user 1,
11-20 to user 2, ...) and a title/body for the POST and PUT bodies.

The values contain no commas or quotes, so the file needs no CSV quoting and can
be pasted into a JSON body as-is. A fixed seed keeps the file reproducible.

Usage:
    python scripts/generate_test_data.py [--rows 200] [--seed 9]
"""

import argparse
import csv
import random
from pathlib import Path

HOMEWORK_DIR = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = HOMEWORK_DIR / "jmeter" / "data" / "posts.csv"

TOPICS = [
    "caching",
    "connection pooling",
    "compression",
    "latency budgets",
    "think time",
    "percentiles",
    "throughput",
    "error budgets",
    "spike handling",
    "capacity planning",
    "rate limiting",
    "keep-alive",
    "load generators",
    "baselines",
    "regressions",
]
VERBS = [
    "Notes on",
    "Lessons about",
    "A short guide to",
    "Questions about",
    "Measuring",
    "Tuning",
]
SENTENCES = [
    "This draft was written by a virtual user during a JMeter run.",
    "The numbers in this post come from a performance test.",
    "Response times are reported as percentiles and not only averages.",
    "Think time keeps the simulated traffic close to real usage.",
    "The service under test is a public mock API.",
    "Every request is checked with assertions on status code and body.",
]
POSTS_IN_API = 100
POSTS_PER_USER = 10


def build_rows(count: int, seed: int) -> list[dict[str, str]]:
    """Return ``count`` rows of reproducible author data."""
    rng = random.Random(seed)
    rows = []
    for index in range(count):
        post_id = index % POSTS_IN_API + 1
        owner_id = (post_id - 1) // POSTS_PER_USER + 1
        title = f"{rng.choice(VERBS)} {rng.choice(TOPICS)} #{index + 1:03d}"
        body = " ".join(rng.sample(SENTENCES, k=3))
        rows.append(
            {
                "editPostId": str(post_id),
                "authorId": str(owner_id),
                "title": title,
                "body": body,
            }
        )
    rng.shuffle(rows)
    return rows


def main() -> None:
    """Write the CSV file."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--rows", type=int, default=200, help="number of data rows (default 200)"
    )
    parser.add_argument("--seed", type=int, default=9, help="random seed (default 9)")
    parser.add_argument(
        "--output", type=Path, default=DEFAULT_OUTPUT, help="CSV file to write"
    )
    args = parser.parse_args()

    rows = build_rows(args.rows, args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {args.output}")


if __name__ == "__main__":
    main()
