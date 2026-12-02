"""Sample what the API process costs while a JMeter scenario runs.

JMeter only sees the outside of the system under test. To claim that a request time is
set by one saturated CPU core rather than by the network or by the disk, the API process
has to be watched from the machine it runs on. This samples, once per interval:

* the CPU share of the node process, as a percentage of one core, read from `top`. The
  machine has 8 cores, so 100 here means one core fully busy and seven idle, which is
  the signature of a single-threaded server that has run out of room;
* its resident memory, to show the ceiling is not memory;
* the size of the json-server database file and how many plans it holds, because the
  cost of every write grows with that file.

Each row carries the epoch milliseconds, which is the same clock JMeter writes in the
`timeStamp` column of the result file, so the two can be lined up.

Usage:

    python3 scripts/resource_monitor.py --duration 320 \\
        --db-file /path/to/mealprep/api/db.json \\
        --out monitoring/load_test_resources.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path
from types import FrameType
from typing import Dict, List, Optional

CPU_ROW = re.compile(r"^\s*(\d+)\s+([\d.]+)")
DEFAULT_PATTERN = "node api/server.cjs"

STOP = {"requested": False}


def request_stop(_signum: int, _frame: Optional[FrameType]) -> None:
    """Finish the current interval and write the file."""
    STOP["requested"] = True


def find_pid(pattern: str) -> int:
    """Return the pid of the process whose command line contains the pattern."""
    found = subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True, check=False)
    pids = [line for line in found.stdout.split() if line.isdigit()]
    if not pids:
        raise RuntimeError(f"no process matches {pattern!r}; start the API first")
    return int(pids[0])


def sample_process(pid: int) -> Dict[str, float]:
    """One instantaneous CPU and memory reading for the process.

    Three frames are asked for and the last one is used. The first frame of `top` is an
    average over the whole life of the process, so it is useless here, and the second one
    was measured to be wrong as well: against a load that kept one core fully busy, the
    second frame read 72.8% while the third read 100.3%, repeatably. Reading the second
    frame would have scaled every number in this file by about 0.73.
    """
    completed = subprocess.run(
        ["/usr/bin/top", "-l", "3", "-s", "1", "-pid", str(pid), "-stats", "pid,cpu,mem"],
        capture_output=True,
        text=True,
        check=False,
    )
    frames = completed.stdout.split("PID")
    cpu_percent = 0.0
    memory_mb = 0.0
    for line in reversed(frames[-1].splitlines()):
        match = CPU_ROW.match(line)
        if match and int(match.group(1)) == pid:
            cpu_percent = float(match.group(2))
            memory_mb = parse_memory(line)
            break
    return {"cpu_percent": cpu_percent, "rss_mb": memory_mb}


MEMORY_UNITS = {"K": 1 / 1024, "M": 1.0, "G": 1024.0, "B": 1 / 1024 / 1024}


def parse_memory(line: str) -> float:
    """Read the MEM column of a top row and return megabytes.

    The column carries its own unit suffix, and `top` appends a `+` or `-` to a value that
    changed since the previous frame, so both have to be stripped before parsing.
    """
    for token in reversed(line.split()):
        cleaned = token.rstrip("+-")
        if len(cleaned) > 1 and cleaned[-1] in MEMORY_UNITS:
            number = cleaned[:-1]
            if number.replace(".", "", 1).isdigit():
                return float(number) * MEMORY_UNITS[cleaned[-1]]
    return 0.0


def sample_database(db_file: Optional[Path]) -> Dict[str, float]:
    """Size of the json-server database and the number of plans it holds."""
    if db_file is None or not db_file.is_file():
        return {"db_kb": 0.0, "stored_plans": 0}
    size_kb = round(os.path.getsize(db_file) / 1024, 1)
    try:
        with db_file.open(encoding="utf-8") as handle:
            plans = len(json.load(handle)["plans"])
    except (ValueError, KeyError, OSError):
        # The file is rewritten in full on every write, so a read can land mid-rename.
        plans = -1
    return {"db_kb": size_kb, "stored_plans": plans}


def monitor(args: argparse.Namespace) -> List[Dict[str, object]]:
    """Sample until the duration runs out or the process is asked to stop."""
    pid = args.pid or find_pid(args.pattern)
    db_file = Path(args.db_file) if args.db_file else None
    print(f"watching pid {pid}, one sample per {args.interval} s, for up to {args.duration} s")
    rows: List[Dict[str, object]] = []
    first = time.time()
    deadline = first + args.duration
    while not STOP["requested"] and time.time() < deadline:
        started = time.time()
        row: Dict[str, object] = {
            "epoch_ms": int(started * 1000),
            "elapsed_s": round(started - first, 1),
        }
        row.update(sample_process(pid))
        row.update(sample_database(db_file))
        rows.append(row)
        remaining = args.interval - (time.time() - started)
        if remaining > 0:
            time.sleep(remaining)
    return rows


def write_csv(rows: List[Dict[str, object]], out_file: Path) -> None:
    """Persist the samples."""
    if not rows:
        print("no samples taken")
        return
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with out_file.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    peak = max(float(row["cpu_percent"]) for row in rows)
    print(f"wrote {out_file} ({len(rows)} samples, peak {peak:.1f}% of one core)")


def parse_args() -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(description="Sample the CPU, memory and database size of the API process.")
    parser.add_argument("--pid", type=int, default=0, help="process to watch; found from --pattern when omitted")
    parser.add_argument("--pattern", default=DEFAULT_PATTERN, help="command line fragment used to find the process")
    parser.add_argument("--interval", type=float, default=3.0, help="seconds between samples")
    parser.add_argument("--duration", type=float, default=330.0, help="how long to keep sampling")
    parser.add_argument("--db-file", default=os.environ.get("MEALPREP_DB", ""))
    parser.add_argument("--out", default="monitoring/resources.csv")
    return parser.parse_args()


def main() -> None:
    """Entry point."""
    signal.signal(signal.SIGINT, request_stop)
    signal.signal(signal.SIGTERM, request_stop)
    args = parse_args()
    try:
        rows = monitor(args)
    except RuntimeError as error:
        print(error, file=sys.stderr)
        sys.exit(1)
    write_csv(rows, Path(args.out))


if __name__ == "__main__":
    main()
