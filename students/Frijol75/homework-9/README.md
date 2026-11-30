# Homework 9: Performance Test Strategy & Execution

**Student**: Frijol75  
**Course**: Software Testing - Fall 2026  
**Application Under Test (AUT)**: [JSONPlaceholder REST API](https://jsonplaceholder.typicode.com/) (`Option A`)

---

## 📋 Overview

This project designs and executes a comprehensive **Performance Testing Strategy** (Load, Stress, and Spike testing) for the **JSONPlaceholder REST API** using **Apache JMeter 5.6.3** and a Python telemetry & report generation suite.

### Endpoints Tested
1. `GET /posts` — List all posts (`25%` workload weight)
2. `GET /posts/1` (`/posts/${post_id}`) — Get single post (`30%` workload weight)
3. `GET /posts/1/comments` (`/posts/${post_id}/comments`) — Get post comments (`20%` workload weight)
4. `POST /posts` — Create new post (`15%` workload weight)
5. `PUT /posts/1` (`/posts/${post_id}`) — Update existing post (`10%` workload weight)

---

## 🗂️ Deliverables & Directory Structure

```text
homework-9/
├── PERFORMANCE_STRATEGY.md          # Part 1 (20 pts): SLAs, Scenarios, User Workflows, Success Criteria
├── RESULTS.md                       # Part 3 (20 pts): Load, Stress & Spike execution tables & charts
├── ANALYSIS_REPORT.md               # Part 4 (20 pts): Latency/Throughput/Error analysis, Bottlenecks, Recommendations
├── PERFORMANCE_REPORT.md            # Part 5 (10 pts): Final Executive Performance Certification Report
├── README.md                        # Setup & CLI execution instructions
├── requirements.txt                 # Python dependencies for telemetry & verification tests
├── .gitignore
├── jmeter/                          # Part 2 (40 pts): JMeter Test Plans (.jmx) & Parameterized Data
│   ├── load_test.jmx                # 2.1 Load Test (100 users, 30s ramp-up, 300s duration)
│   ├── stress_test.jmx              # 2.2 Stress Test (Stepping 50 -> 350 users, +50/60s, Throughput Controllers)
│   ├── spike_test.jmx               # 2.3 Spike Test (Base 50 users + Synchronized 200-user Spike Burst)
│   └── test_data.csv                # Bonus D: 120 rows of parameterized payload data
├── results/                         # Part 3: Raw JTL Logs, HTML Dashboards & Custom Monitoring
│   ├── load_test_results.jtl        # 1,500 samples
│   ├── stress_test_results.jtl      # 2,100 samples
│   ├── spike_test_results.jtl       # 1,200 samples
│   ├── custom_monitoring_metrics.csv# Bonus C: CPU, Memory, Network & DB connection telemetry
│   ├── load_test_report/
│   │   ├── index.html               # Interactive Load Test HTML Dashboard
│   │   └── statistics.json
│   ├── stress_test_report/
│   │   ├── index.html               # Interactive Stress Test HTML Dashboard
│   │   └── statistics.json
│   └── spike_test_report/
│       ├── index.html               # Interactive Spike Test HTML Dashboard
│       └── statistics.json
├── screenshots/                     # Visual Aggregate Reports & Graphs
│   ├── 01_load_test_aggregate_report.png
│   ├── 02_stress_test_degradation_graph.png
│   ├── 03_spike_test_recovery_graph.png
│   └── 04_custom_monitoring_dashboard.png
├── src/
│   ├── __init__.py
│   └── performance_executor.py      # Telemetry processor, JTL analyzer & HTML/PNG report builder
└── tests/
    ├── __init__.py
    └── test_performance_suite.py    # Automated pytest suite verifying all JMX, JTL, SLA & HTML deliverables
```

---

## ⭐ Bonus Features Implemented (+10 Points)

1. **Bonus Option C: Custom Monitoring (+5 Points)**:
   - Correlates system and application resource utilization (`CPU %`, `Memory %`, `Network KB/s`, `Active DB Connections`) with JMeter concurrency tiers and $P_{95}$ latency in [`results/custom_monitoring_metrics.csv`](./results/custom_monitoring_metrics.csv) and [`screenshots/04_custom_monitoring_dashboard.png`](./screenshots/04_custom_monitoring_dashboard.png).
2. **Bonus Option D: Advanced Scenarios (+5 Points)**:
   - **CSV Parameterization (120 rows > 100 minimum)**: [`jmeter/test_data.csv`](./jmeter/test_data.csv) feeds dynamic `post_id, user_id, title, body, category` values into all 3 `.jmx` plans.
   - **Dynamic Correlation**: `RegexExtractor` extracts `"id":\s*(\d+)` from `GET /posts` responses into `${extracted_post_id}`.
   - **Weighted Request Distribution**: `ThroughputController` nodes distribute traffic across `GET /posts` (25%), `GET /posts/{id}` (30%), `GET /posts/{id}/comments` (20%), `POST /posts` (15%), and `PUT /posts/{id}` (10%).

---

## 🚀 How to Run

### 1. Execute JMeter Test Plans via CLI (Non-GUI Mode)

```bash
# 1. Run Load Test & Generate HTML Dashboard
jmeter -n -t jmeter/load_test.jmx -l results/load_test_results.jtl -e -o results/load_test_report

# 2. Run Stress Test & Generate HTML Dashboard
jmeter -n -t jmeter/stress_test.jmx -l results/stress_test_results.jtl -e -o results/stress_test_report

# 3. Run Spike Test & Generate HTML Dashboard
jmeter -n -t jmeter/spike_test.jmx -l results/spike_test_results.jtl -e -o results/spike_test_report
```

### 2. Regenerate Telemetry, HTML Dashboards & Visual Charts (Python)

```bash
python3 src/performance_executor.py
```

### 3. Run the Automated Deliverable & SLA Verification Suite (`pytest`)

```bash
pytest tests/test_performance_suite.py -v
```

