"""Reproduces Sec. IV-C (Table II, VI): edge node resource utilization and
response-time metrics under low/normal/peak EV charging workloads.

Generates:
  results/edge_performance_table.csv
  results/edge_performance_chart.png
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import csv
import matplotlib.pyplot as plt

from experiments.plotting import CATEGORICAL, apply_style
from evshield.edge_metrics import workload_sweep

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
WORKLOADS = [200, 500, 1500]
WORKLOAD_LABELS = ["Low (200)", "Normal (500)", "Peak (1500)"]


def main() -> None:
    RESULTS_DIR.mkdir(exist_ok=True)
    apply_style()

    metrics = workload_sweep(WORKLOADS)
    with open(RESULTS_DIR / "edge_performance_table.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Metric"] + WORKLOAD_LABELS)
        w.writerow(["Detection Latency (ms)"] + [f"{m.detection_latency_ms:.1f}" for m in metrics])
        w.writerow(["Edge Response Time (ms)"] + [f"{m.edge_response_ms:.1f}" for m in metrics])
        w.writerow(["Consensus Latency (ms)"] + [f"{m.consensus_latency_ms:.0f}" for m in metrics])
        w.writerow(["CPU Utilization (%)"] + [f"{m.cpu_pct:.0f}" for m in metrics])
        w.writerow(["Memory Usage (GB)"] + [f"{m.memory_gb:.1f}" for m in metrics])
        w.writerow(["Cloud Offload Rate (%)"] + [f"{m.cloud_offload_pct:.1f}" for m in metrics])

    for label, m in zip(WORKLOAD_LABELS, metrics):
        print(f"{label:15s} detection={m.detection_latency_ms:.1f}ms response={m.edge_response_ms:.1f}ms "
              f"cpu={m.cpu_pct:.0f}% mem={m.memory_gb:.1f}GB offload={m.cloud_offload_pct:.1f}% "
              f"total_latency(w/ consensus)={m.total_latency_ms:.1f}ms")

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14, 4.5))
    x = range(len(WORKLOADS))
    ax1.plot(x, [m.detection_latency_ms for m in metrics], marker="o", label="Detection Latency", color=CATEGORICAL["blue"])
    ax1.plot(x, [m.edge_response_ms for m in metrics], marker="o", label="Edge Response Time", color=CATEGORICAL["orange"])
    ax1.set_xticks(list(x), WORKLOAD_LABELS)
    ax1.set_ylabel("ms")
    ax1.set_title("Latency vs. Workload")
    ax1.legend(fontsize=8)

    ax2.plot(x, [m.cpu_pct for m in metrics], marker="o", color=CATEGORICAL["red"])
    ax2.set_xticks(list(x), WORKLOAD_LABELS)
    ax2.set_ylabel("CPU Utilization (%)")
    ax2.set_title("CPU vs. Workload")

    ax3.plot(x, [m.memory_gb for m in metrics], marker="o", color=CATEGORICAL["violet"])
    ax3.set_xticks(list(x), WORKLOAD_LABELS)
    ax3.set_ylabel("Memory Usage (GB)")
    ax3.set_title("Memory vs. Workload")

    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "edge_performance_chart.png", dpi=150)
    plt.close(fig)

    print(f"\nSaved table and chart to {RESULTS_DIR}")


if __name__ == "__main__":
    main()
