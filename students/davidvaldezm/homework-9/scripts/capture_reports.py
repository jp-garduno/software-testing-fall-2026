import argparse
import csv
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jmeter-home", type=Path, required=True)
    args = parser.parse_args()
    runtime = ROOT / ".runtime"
    runtime.mkdir(exist_ok=True)
    classpath = os.pathsep.join(
        str(path)
        for path in (
            args.jmeter_home / "lib/*",
            args.jmeter_home / "lib/ext/*",
            runtime,
        )
    )
    subprocess.run(
        [
            "javac",
            "-cp",
            classpath,
            "-d",
            str(runtime),
            str(ROOT / "scripts/AggregateCapture.java"),
        ],
        check=True,
    )
    columns = ("timeStamp", "elapsed", "label", "success", "bytes", "sentBytes")
    for scenario in ("load", "stress", "spike"):
        source = ROOT / f"results/{scenario}_test_results.jtl"
        normalized = runtime / f"{scenario}_aggregate.csv"
        with source.open(encoding="utf-8", newline="") as original:
            rows = list(csv.DictReader(original))
        with normalized.open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        subprocess.run(
            [
                "java",
                "-Djava.awt.headless=true",
                "-cp",
                classpath,
                "AggregateCapture",
                str(args.jmeter_home),
                str(normalized),
                str(ROOT / f"screenshots/{scenario}_aggregate.png"),
            ],
            check=True,
            timeout=30,
        )


if __name__ == "__main__":
    main()
