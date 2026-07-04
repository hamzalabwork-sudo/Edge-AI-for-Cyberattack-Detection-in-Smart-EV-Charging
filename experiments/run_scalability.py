"""Reproduces Sec. IV-C (Table VII): scalability with increasing numbers of
EV charging stations.

Generates:
  results/scalability_table.csv
  results/scalability_chart.png
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import csv
import matplotlib.pyplot as plt

from experiments.plotting import CATEGORICAL, apply_style
from evshield.blockchain_sim import scalability_sweep

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
STATION_COUNTS = [20, 60, 100, 140, 180, 200]


def main() -> None:
    RESULTS_DIR.mkdir(exist_ok=True)
    apply_style()

    points = scalability_sweep(STATION_COUNTS)
    with open(RESULTS_DIR / "scalability_table.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Stations", "Detection Accuracy (%)", "TPS (PureChain)", "Avg. Latency (ms)", "CPU Usage (%)"])
        for p in points:
            w.writerow([p.n_stations, f"{p.accuracy_pct:.1f}", f"{p.tps:.0f}", f"{p.latency_ms:.1f}", f"{p.cpu_pct:.0f}"])
            print(f"stations={p.n_stations:4d}  accuracy={p.accuracy_pct:.1f}%  tps={p.tps:.0f}  "
                  f"latency={p.latency_ms:.1f}ms  cpu={p.cpu_pct:.0f}%")

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))
    stations = [p.n_stations for p in points]

    axes[0].plot(stations, [p.accuracy_pct for p in points], marker="o", color=CATEGORICAL["blue"])
    axes[0].set_xlabel("Number of Charging Stations")
    axes[0].set_ylabel("Detection Accuracy (%)")
    axes[0].set_title("Accuracy vs. Scale")

    axes[1].plot(stations, [p.tps for p in points], marker="o", color=CATEGORICAL["orange"])
    axes[1].set_xlabel("Number of Charging Stations")
    axes[1].set_ylabel("Throughput (TPS)")
    axes[1].set_title("Throughput vs. Scale")

    axes[2].plot(stations, [p.latency_ms for p in points], marker="o", color=CATEGORICAL["red"], label="Latency (ms)")
    axes[2].set_xlabel("Number of Charging Stations")
    axes[2].set_ylabel("Avg. Latency (ms)")
    axes[2].set_title("Latency vs. Scale")

    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "scalability_chart.png", dpi=150)
    plt.close(fig)

    print(f"\nSaved table and chart to {RESULTS_DIR}")


if __name__ == "__main__":
    main()
