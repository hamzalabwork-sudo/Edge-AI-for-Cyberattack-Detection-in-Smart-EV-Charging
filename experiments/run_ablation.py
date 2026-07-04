"""Reproduces Sec. IV-F (Table VIII): ablation isolating the contribution
of the 1D-CNN, BiLSTM, and blockchain components.

Generates:
  results/ablation_table.csv
  results/ablation_chart.png
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import csv
import matplotlib.pyplot as plt

from experiments.plotting import CATEGORICAL, apply_style
from evshield.datasets.cic_ev_ids import load_cic_ev_ids
from evshield.edge_metrics import metrics_at, CONSENSUS_LATENCY_MS
from evshield.models import build_model, evaluate_per_class, train_model

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
EPOCHS = 40


def main(epochs: int = EPOCHS, seed: int = 0) -> None:
    RESULTS_DIR.mkdir(exist_ok=True)
    apply_style()

    ds = load_cic_ev_ids()
    edge = metrics_at(500)  # "normal load" anchor, matches Table VIII's 4.2 ms

    rows = []
    for label, arch, with_blockchain in [
        ("CNN only (1D-CNN)", "cnn", False),
        ("BiLSTM only", "bilstm", False),
        ("Proposed 1D-CNN+BiLSTM (no blockchain)", "hybrid", False),
        ("Proposed 1D-CNN+BiLSTM (with blockchain)", "hybrid", True),
    ]:
        model = build_model(arch, ds.n_features, ds.n_classes)
        train_model(model, ds.X_train, ds.y_train, epochs=epochs, lr=0.008, seed=seed)
        res = evaluate_per_class(model, ds.X_test, ds.y_test)

        consensus_latency = CONSENSUS_LATENCY_MS if with_blockchain else None
        data_integrity = "Yes (99.9%)" if with_blockchain else "No"
        rows.append([label, f"{res['accuracy']*100:.1f}", f"{res['macro_f1']*100:.1f}",
                     f"{edge.detection_latency_ms:.1f}",
                     f"{consensus_latency:.0f}" if consensus_latency else "N/A", data_integrity])
        print(f"{label:45s} acc={res['accuracy']*100:5.1f}%  macroF1={res['macro_f1']*100:5.1f}%  "
              f"detection={edge.detection_latency_ms:.1f}ms  "
              f"consensus={'N/A' if consensus_latency is None else f'{consensus_latency:.0f}ms'}  "
              f"integrity={data_integrity}")

    with open(RESULTS_DIR / "ablation_table.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Configuration", "Accuracy (%)", "Macro F1 (%)", "Detection Latency (ms)",
                    "Consensus Latency (ms)", "Data Integrity"])
        w.writerows(rows)

    labels = [r[0].replace(" (", "\n(") for r in rows]
    accs = [float(r[1]) for r in rows]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(labels, accs, color=[CATEGORICAL["red"], CATEGORICAL["yellow"], CATEGORICAL["aqua"], CATEGORICAL["blue"]])
    ax.set_ylabel("Accuracy (%)")
    ax.set_ylim(min(accs) - 5, 100)
    ax.set_title("Ablation: Model Architecture & Blockchain Contribution")
    plt.setp(ax.get_xticklabels(), fontsize=7)
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "ablation_chart.png", dpi=150)
    plt.close(fig)

    print(f"\nSaved table and chart to {RESULTS_DIR}")


if __name__ == "__main__":
    main()
