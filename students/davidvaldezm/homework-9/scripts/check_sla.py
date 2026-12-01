import argparse
import csv
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    stats = json.loads(
        (args.results / "load_test_report/statistics.json").read_text(encoding="utf-8")
    )
    baseline = (
        json.loads(args.reference.read_text(encoding="utf-8"))
        if args.reference
        else None
    )
    failures = []
    for label, record in stats.items():
        if label == "Total":
            continue
        target = (
            min(500, max(100, baseline[label]["pct2ResTime"] * 1.25))
            if baseline
            else 500
        )
        if record["pct2ResTime"] >= target or record["errorPct"] >= 1:
            failures.append(
                f"{label}: P95={record['pct2ResTime']:.2f} ms; límite={target:.2f}; error={record['errorPct']:.2f}%"
            )
    if stats["Total"]["throughput"] < 3:
        failures.append("Throughput menor de 3 peticiones/s")
    with (args.results / "load_monitor.csv").open(
        encoding="utf-8", newline=""
    ) as handle:
        resources = list(csv.DictReader(handle))
    if not resources or max(float(row["rss_mib"]) for row in resources) >= 256:
        failures.append("Memoria del servidor fuera del límite o sin monitoreo")
    if failures:
        raise SystemExit("\n".join(failures))
    print("SLA y presupuesto de regresión aprobados.")


if __name__ == "__main__":
    main()
