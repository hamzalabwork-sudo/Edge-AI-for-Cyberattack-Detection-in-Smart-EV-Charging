"""Reproduces Sec. IV-B (Table V, X): PureChain PoA2 vs. Ethereum PoW and
Tendermint PoS across throughput, latency, energy, storage, and
communication overhead.

Also runs a real local PoA2 consensus simulation (evshield.consensus) to
demonstrate the mechanism generating the "committed" decisions this
comparison is about, rather than only tabulating the analytical
protocol-level numbers.

Generates:
  results/blockchain_comparison_table.csv
  results/blockchain_comparison_chart.png
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import csv
import numpy as np
import matplotlib.pyplot as plt

from experiments.plotting import CATEGORICAL, apply_style
from evshield.blockchain_sim import BLOCKCHAIN_METRICS, PROTOCOLS
from evshield.consensus import PoA2Consensus, make_validators

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"

METRIC_LABELS = {
    "throughput_tps": "Throughput (TPS)",
    "consensus_latency_ms": "Consensus Latency (ms)",
    "block_generation_s": "Block Generation Time (s)",
    "energy_wh_per_1k_tx": "Energy / 1K Txns (Wh)",
    "storage_mb_per_10k_tx": "Storage / 10K Txns (MB)",
    "comm_overhead_kb_per_block": "Comm. Overhead (KB/block)",
}


def main(n_rounds: int = 200, seed: int = 0) -> None:
    RESULTS_DIR.mkdir(exist_ok=True)
    apply_style()

    with open(RESULTS_DIR / "blockchain_comparison_table.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Metric"] + PROTOCOLS)
        for metric, label in METRIC_LABELS.items():
            w.writerow([label] + [str(BLOCKCHAIN_METRICS[metric][i]) for i in range(len(PROTOCOLS))])
    print("Table V/X (analytical protocol comparison, calibrated to the paper's own reported values):")
    for metric, label in METRIC_LABELS.items():
        vals = BLOCKCHAIN_METRICS[metric]
        print(f"  {label:28s} " + "  ".join(f"{p}={v}" for p, v in zip(PROTOCOLS, vals)))

    # --- real local PoA2 consensus run, to back the "PureChain" side with an actual mechanism ---
    validators = make_validators(7, byzantine_ids={0}, seed=seed)
    consensus = PoA2Consensus(validators)
    rng = np.random.default_rng(seed)
    committed = sum(consensus.run_round(block_is_valid=True, rng=rng).committed for _ in range(n_rounds))
    print(f"\nLocal PoA2 mechanism check: {committed}/{n_rounds} rounds committed "
          f"with 1 Byzantine validator present (7 total, 2/3+1 association-weighted quorum required).")

    fig, axes = plt.subplots(2, 3, figsize=(13, 7))
    colors = [CATEGORICAL["red"], CATEGORICAL["yellow"], CATEGORICAL["blue"]]
    for ax, (metric, label) in zip(axes.flat, METRIC_LABELS.items()):
        vals = BLOCKCHAIN_METRICS[metric]
        ax.bar(PROTOCOLS, vals, color=colors)
        ax.set_title(label, fontsize=10)
        if metric in ("throughput_tps",):
            pass
        else:
            ax.set_yscale("log")
        plt.setp(ax.get_xticklabels(), rotation=15, ha="right", fontsize=7)
    fig.suptitle("PureChain (PoA2) vs. PoW vs. PoS")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "blockchain_comparison_chart.png", dpi=150)
    plt.close(fig)

    print(f"\nSaved table and chart to {RESULTS_DIR}")


if __name__ == "__main__":
    main()
