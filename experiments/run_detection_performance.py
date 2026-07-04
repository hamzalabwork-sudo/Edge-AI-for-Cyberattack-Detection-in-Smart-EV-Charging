"""Reproduces Sec. IV-A (Table IV): per-class classification performance of
the proposed 1D-CNN+BiLSTM hybrid model.

Generates:
  results/detection_performance_table.csv
  results/detection_performance_chart.png
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import csv
import numpy as np
import matplotlib.pyplot as plt

from experiments.plotting import CATEGORICAL, apply_style
from evshield.datasets.cic_ev_ids import load_cic_ev_ids
from evshield.models import build_model, evaluate_per_class, train_model

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
EPOCHS = 40


def main(epochs: int = EPOCHS, seed: int = 0) -> None:
    RESULTS_DIR.mkdir(exist_ok=True)
    apply_style()

    ds = load_cic_ev_ids()
    model = build_model("hybrid", ds.n_features, ds.n_classes)
    train_model(model, ds.X_train, ds.y_train, epochs=epochs, lr=0.008, seed=seed)
    res = evaluate_per_class(model, ds.X_test, ds.y_test)

    print(f"Overall accuracy: {res['accuracy']*100:.2f}%  "
          f"Macro P/R/F1: {res['macro_precision']*100:.1f}/{res['macro_recall']*100:.1f}/{res['macro_f1']*100:.1f}%  "
          f"Macro FPR: {res['macro_fpr']*100:.2f}%\n")

    rows = []
    for cname, p, r, f1, fpr in zip(ds.class_names, res["precision"], res["recall"], res["f1"], res["fpr"]):
        rows.append([cname, f"{p*100:.1f}", f"{r*100:.1f}", f"{f1*100:.1f}", f"{fpr*100:.1f}"])
        print(f"  {cname:22s} P={p*100:5.1f}% R={r*100:5.1f}% F1={f1*100:5.1f}% FPR={fpr*100:4.1f}%")
    rows.append(["Macro Average", f"{res['macro_precision']*100:.1f}", f"{res['macro_recall']*100:.1f}",
                 f"{res['macro_f1']*100:.1f}", f"{res['macro_fpr']*100:.1f}"])

    with open(RESULTS_DIR / "detection_performance_table.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Attack Class", "Precision (%)", "Recall (%)", "F1-Score (%)", "FPR (%)"])
        w.writerows(rows)

    x = np.arange(len(ds.class_names))
    width = 0.35
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(x - width / 2, res["precision"] * 100, width, label="Precision", color=CATEGORICAL["blue"])
    ax.bar(x + width / 2, res["recall"] * 100, width, label="Recall", color=CATEGORICAL["orange"])
    ax.set_xticks(x, ds.class_names, rotation=20, ha="right", fontsize=8)
    ax.set_ylabel("%")
    ax.set_ylim(80, 101)
    ax.set_title(f"Per-Class Detection Performance (Hybrid 1D-CNN+BiLSTM, {res['accuracy']*100:.1f}% overall accuracy)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "detection_performance_chart.png", dpi=150)
    plt.close(fig)

    print(f"\nSaved table and chart to {RESULTS_DIR}")


if __name__ == "__main__":
    main()
