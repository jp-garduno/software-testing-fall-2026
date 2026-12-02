"""Write the committed copy of a .jtl: every k-th sample of the full file, with k the smallest value that fits.

The repository's pre-commit hook rejects files over 1000 KB and a stress test produces millions of samples (the full
stress file is over a gigabyte), so the full files stay in results/raw/ (ignored by git) and results/<name>_test_results.jtl
holds a systematic 1-in-k sample (same header and columns, so JMeter and any CSV tool can open it). The HTML reports and
every figure in the written reports are computed from the FULL data. A file that already fits is copied unchanged (k = 1).
The file is streamed record by record, never loaded whole (an error record spans several lines, so lines are not records).

Usage (from homework-9/):  python scripts/thin_jtl.py load|stress|spike
"""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIMIT_BYTES = 900_000


def write_every(source, target, k):
    """Write every k-th record (CSV-aware: an error record spans several lines). Return (records seen, kept, bytes)."""
    seen = kept = 0
    with open(source, newline="", encoding="utf-8") as reader, open(
        target, "w", newline="", encoding="utf-8"
    ) as writer:
        records = csv.reader(reader)
        out = csv.writer(writer, lineterminator="\n")
        header = next(records)
        out.writerow(header)
        for record in records:
            if len(record) == len(header):  # drops a truncated last record
                if seen % k == 0:
                    out.writerow(record)
                    kept += 1
                seen += 1
    return seen, kept, Path(target).stat().st_size


def main(name):
    source = ROOT / "results" / "raw" / f"{name}_test_results.jtl"
    target = ROOT / "results" / f"{name}_test_results.jtl"
    total_bytes = source.stat().st_size
    k = max(1, -(-int(total_bytes / 0.85) // LIMIT_BYTES))  # first guess from the average record size, with 15% margin
    while True:
        seen, kept, size = write_every(source, target, k)
        if size <= LIMIT_BYTES:
            break
        k += max(1, k // 10)
    print(
        f"{name}: {seen} samples ({total_bytes / 1e6:.0f} MB) in the full file; kept 1 in {k} -> {kept} samples, {size / 1000:.0f} KB"
    )


if __name__ == "__main__":
    main(sys.argv[1])
