"""Sample server, load generator and database metrics once per second."""
import csv
import json
import threading
import time
from pathlib import Path

import psutil

FIELDS = ["timeStamp", "server_cpu_pct", "server_rss_mb", "jmeter_cpu_pct",
          "jmeter_rss_mb", "system_cpu_pct", "loopback_mb_s", "server_requests",
          "db_queries", "db_time_ms", "db_file_mb"]


class Monitor(threading.Thread):
    def __init__(self, server_pid, jmeter_pid, stats_dir, db_path, out_file):
        super().__init__(daemon=True)
        self.roots = {"server": server_pid, "jmeter": jmeter_pid}
        self.stats_dir, self.db_path, self.out_file = Path(stats_dir), Path(db_path), out_file
        self.stop_event = threading.Event()
        self.processes = {}

    def usage(self, root_pid):
        """CPU % (100 = one full core) and resident memory of a process tree."""
        cpu = rss = 0.0
        try:
            root = psutil.Process(root_pid)
            tree = [root, *root.children(recursive=True)]
        except psutil.Error:
            return cpu, rss
        for found in tree:
            proc = self.processes.setdefault(found.pid, found)
            try:
                cpu += proc.cpu_percent(None)
                rss += proc.memory_info().rss
            except psutil.Error:
                pass
        return cpu, rss / 1e6

    def app_totals(self):
        totals = {"requests": 0, "queries": 0, "db_seconds": 0.0}
        for path in self.stats_dir.glob("worker-*.json"):
            data = json.loads(path.read_text())
            for key in totals:
                totals[key] += data[key]
        return totals

    def loopback_bytes(self):
        nics = psutil.net_io_counters(pernic=True)
        return sum(v.bytes_sent for k, v in nics.items() if k.lower().startswith(("lo", "loopback")))

    def run(self):
        with open(self.out_file, "w", newline="") as handle:
            writer = csv.DictWriter(handle, FIELDS)
            writer.writeheader()
            previous, net, last = self.app_totals(), self.loopback_bytes(), time.time()
            psutil.cpu_percent(None)
            while not self.stop_event.wait(1.0):
                now = time.time()
                span = now - last
                server_cpu, server_rss = self.usage(self.roots["server"])
                jm_cpu, jm_rss = self.usage(self.roots["jmeter"])
                totals, net_now = self.app_totals(), self.loopback_bytes()
                db_files = [self.db_path, Path(f"{self.db_path}-wal")]
                writer.writerow(dict(
                    timeStamp=int(now * 1000),
                    server_cpu_pct=round(server_cpu, 1), server_rss_mb=round(server_rss, 1),
                    jmeter_cpu_pct=round(jm_cpu, 1), jmeter_rss_mb=round(jm_rss, 1),
                    system_cpu_pct=psutil.cpu_percent(None),
                    loopback_mb_s=round((net_now - net) / 1e6 / span, 3),
                    server_requests=round((totals["requests"] - previous["requests"]) / span, 1),
                    db_queries=round((totals["queries"] - previous["queries"]) / span, 1),
                    db_time_ms=round((totals["db_seconds"] - previous["db_seconds"]) * 1000 / span, 1),
                    db_file_mb=round(sum(f.stat().st_size for f in db_files if f.exists()) / 1e6, 2)))
                handle.flush()
                previous, net, last = totals, net_now, now

    def stop(self):
        self.stop_event.set()
        self.join(timeout=5)
