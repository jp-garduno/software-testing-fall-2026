"""Measure the replica as it is, with compact JSON only (COMPACT=1) and with compact JSON plus an in-memory response
cache (CACHE=1), same load, repetitions interleaved.

Browsing users with 0-100 ms think time for 45 s, steady state after 15 s (the same method as compare_cluster.py).
Usage (from homework-9/):  python scripts/compare_cache.py [repetitions]
"""

import os
import subprocess
import sys
import time
from pathlib import Path

import compare_cluster as cc

ROOT = Path(__file__).resolve().parent.parent
VARIANTS = {
    "default (indented JSON)": {},
    "compact JSON only": {"COMPACT": "1"},
    "compact JSON + cache": {"CACHE": "1"},
}


def main():
    repetitions = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    print("| Server | Users | Run | Throughput (req/s) | Avg of successes (ms) | p95 of successes (ms) | Errors |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for run in range(1, repetitions + 1):
        for users in cc.USERS:
            for name, extra in VARIANTS.items():
                cc.stop_server()
                # pylint: disable-next=consider-using-with
                subprocess.Popen(
                    ["node", "server.js"],
                    cwd=ROOT / "app",
                    env=dict(os.environ, **extra),
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                time.sleep(2.5)
                result = cc.measure(users)
                print(
                    f"| {name} | {users} | {run} | {result['throughput']:.0f} | {result['avg']:.1f} | "
                    f"{result['p95']} | {result['errors']:.2f}% |",
                    flush=True,
                )
    cc.stop_server()


if __name__ == "__main__":
    main()
