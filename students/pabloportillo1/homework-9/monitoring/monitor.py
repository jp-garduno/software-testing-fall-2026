"""Record the CPU, memory, throttling and network use of a Docker container once per second.

Reads the Docker Engine stats stream from the local socket, so it needs no extra packages and adds no load
inside the container. Stops on Ctrl+C or SIGTERM.

    python monitoring/monitor.py hw9-api results/load_test_monitor.csv --cpu-limit 0.25
"""

import argparse
import csv
import http.client
import json
import signal
import socket
import sys
import time
from pathlib import Path

DOCKER_SOCKET = "/var/run/docker.sock"
FIELDS = [
    "timestamp_ms",
    "cpu_cores",
    "cpu_percent_of_limit",
    "memory_mb",
    "throttled_periods",
    "throttled_ms",
    "net_rx_kb",
    "net_tx_kb",
]


class DockerSocketConnection(http.client.HTTPConnection):
    """HTTP connection to the Docker Engine API over its Unix socket."""

    def __init__(self, socket_path: str):
        super().__init__("localhost")
        self.socket_path = socket_path

    def connect(self) -> None:
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.connect(self.socket_path)


def network_bytes(stats: dict) -> tuple[int, int]:
    """Return the received and sent bytes summed over every interface of the container."""
    interfaces = stats.get("networks") or {}
    received = sum(interface["rx_bytes"] for interface in interfaces.values())
    sent = sum(interface["tx_bytes"] for interface in interfaces.values())
    return received, sent


def memory_mb(stats: dict) -> float:
    """Return the working-set memory, the figure `docker stats` shows: usage minus reclaimable file cache."""
    memory = stats["memory_stats"]
    cache = memory.get("stats", {}).get("inactive_file", 0)
    return (memory["usage"] - cache) / 1024 / 1024


def to_row(previous: dict, current: dict, elapsed_s: float, cpu_limit: float) -> dict:
    """Turn two consecutive stats snapshots into one row of per-interval usage."""
    cpu_ns = (
        current["cpu_stats"]["cpu_usage"]["total_usage"]
        - previous["cpu_stats"]["cpu_usage"]["total_usage"]
    )
    cores = cpu_ns / 1e9 / elapsed_s
    previous_throttling = previous["cpu_stats"]["throttling_data"]
    current_throttling = current["cpu_stats"]["throttling_data"]
    previous_rx, previous_tx = network_bytes(previous)
    current_rx, current_tx = network_bytes(current)
    return {
        "timestamp_ms": int(time.time() * 1000),
        "cpu_cores": round(cores, 4),
        "cpu_percent_of_limit": round(cores / cpu_limit * 100, 1),
        "memory_mb": round(memory_mb(current), 1),
        "throttled_periods": current_throttling["throttled_periods"]
        - previous_throttling["throttled_periods"],
        "throttled_ms": round(
            (
                current_throttling["throttled_time"]
                - previous_throttling["throttled_time"]
            )
            / 1e6
        ),
        "net_rx_kb": round((current_rx - previous_rx) / 1024, 1),
        "net_tx_kb": round((current_tx - previous_tx) / 1024, 1),
    }


def record(container: str, output: Path, cpu_limit: float) -> None:
    """Stream the container's stats into a CSV file until the process is stopped."""
    connection = DockerSocketConnection(DOCKER_SOCKET)
    connection.request("GET", f"/containers/{container}/stats?stream=true")
    response = connection.getresponse()
    if response.status != 200:
        sys.exit(f"Docker answered {response.status} for container {container!r}")

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        previous, previous_time = None, None
        for line in response:
            current, current_time = json.loads(line), time.monotonic()
            if previous is not None:
                writer.writerow(
                    to_row(previous, current, current_time - previous_time, cpu_limit)
                )
                file.flush()
            previous, previous_time = current, current_time


def main() -> None:
    """Parse the command line and record until stopped."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("container", help="container name or id")
    parser.add_argument("output", type=Path, help="CSV file to write")
    parser.add_argument(
        "--cpu-limit",
        type=float,
        default=1.0,
        help="CPUs given to the container (docker --cpus)",
    )
    args = parser.parse_args()

    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        record(args.container, args.output, args.cpu_limit)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
