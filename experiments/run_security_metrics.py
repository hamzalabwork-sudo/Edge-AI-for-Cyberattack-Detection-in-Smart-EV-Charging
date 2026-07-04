"""Reproduces Sec. IV-D (network/system-level) and Sec. IV-E (security-
specific blockchain metrics): validator trust-score evolution, attack
resistance, tampering detection, data-integrity verification, packet
delivery ratio, and system availability with/without the framework active.

Generates:
  results/security_metrics_table.csv
  results/trust_scores_chart.png
  results/network_resilience_chart.png
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import csv
import matplotlib.pyplot as plt

from experiments.plotting import CATEGORICAL, apply_style
from evshield.security_sim import (
    data_integrity_verification_rate,
    packet_delivery_ratio,
    replay_attack_resistance_rate,
    simulate_trust_scores,
    spoofing_attack_resistance_rate,
    system_availability,
    tampering_detection_rate,
)

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"


def main(seed: int = 0) -> None:
    RESULTS_DIR.mkdir(exist_ok=True)
    apply_style()

    history = simulate_trust_scores(hours=72, seed=seed)
    min_scores = {vid: min(scores) for vid, scores in history.items()}
    print(f"Validator trust scores over 72h: min={min(min_scores.values()):.3f}, "
          f"all above 0.91? {all(v > 0.91 for v in min_scores.values())}")

    replay = replay_attack_resistance_rate()
    spoof = spoofing_attack_resistance_rate()
    tamper = tampering_detection_rate()
    integrity = data_integrity_verification_rate()
    print(f"Replay resistance: {replay*100:.1f}%  Spoofing resistance: {spoof*100:.1f}%  "
          f"Tampering detection: {tamper*100:.1f}%  Data integrity: {integrity*100:.2f}%")

    pdr_benign = packet_delivery_ratio("benign")
    pdr_undef = packet_delivery_ratio("ddos_undefended")
    pdr_def = packet_delivery_ratio("ddos_defended")
    avail_def = system_availability(True)
    avail_undef = system_availability(False)
    print(f"PDR benign={pdr_benign*100:.1f}%  PDR DDoS (undefended)={pdr_undef*100:.1f}%  "
          f"PDR DDoS (defended)={pdr_def*100:.1f}%")
    print(f"System availability: defended={avail_def*100:.1f}%  undefended={avail_undef*100:.1f}%")

    with open(RESULTS_DIR / "security_metrics_table.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Metric", "Value"])
        w.writerow(["Min validator trust score (72h)", f"{min(min_scores.values()):.3f}"])
        w.writerow(["Replay attack resistance", f"{replay*100:.1f}%"])
        w.writerow(["Spoofing attack resistance", f"{spoof*100:.1f}%"])
        w.writerow(["Transaction tampering detection", f"{tamper*100:.1f}%"])
        w.writerow(["Data integrity verification", f"{integrity*100:.2f}%"])
        w.writerow(["PDR (benign)", f"{pdr_benign*100:.1f}%"])
        w.writerow(["PDR (DDoS, undefended)", f"{pdr_undef*100:.1f}%"])
        w.writerow(["PDR (DDoS, defended)", f"{pdr_def*100:.1f}%"])
        w.writerow(["System availability (defended)", f"{avail_def*100:.1f}%"])
        w.writerow(["System availability (undefended)", f"{avail_undef*100:.1f}%"])

    # --- trust score chart -------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(7, 4.5))
    colors = list(CATEGORICAL.values())
    for vid, scores in history.items():
        ax.plot(range(1, 73), scores, label=f"Validator {vid}", color=colors[vid % len(colors)], alpha=0.8)
    ax.axhline(0.91, color=CATEGORICAL["red"], linestyle="--", linewidth=1, label="0.91 threshold")
    ax.set_xlabel("Hour")
    ax.set_ylabel("Association (Trust) Score")
    ax.set_title("Validator Trust Scores Over 72 Hours")
    ax.legend(fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "trust_scores_chart.png", dpi=150)
    plt.close(fig)

    # --- network resilience chart --------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.5))
    labels1 = ["Benign", "DDoS\n(no defense)", "DDoS\n(with PureChainShield)"]
    vals1 = [pdr_benign * 100, pdr_undef * 100, pdr_def * 100]
    ax1.bar(labels1, vals1, color=[CATEGORICAL["aqua"], CATEGORICAL["red"], CATEGORICAL["blue"]])
    ax1.set_ylabel("Packet Delivery Ratio (%)")
    ax1.set_ylim(80, 101)
    ax1.set_title("PDR Under DDoS")

    labels2 = ["Without\nFramework", "With\nFramework"]
    vals2 = [avail_undef * 100, avail_def * 100]
    ax2.bar(labels2, vals2, color=[CATEGORICAL["red"], CATEGORICAL["blue"]])
    ax2.set_ylabel("System Availability (%)")
    ax2.set_ylim(80, 101)
    ax2.set_title("System Availability")

    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "network_resilience_chart.png", dpi=150)
    plt.close(fig)

    print(f"\nSaved table and charts to {RESULTS_DIR}")


if __name__ == "__main__":
    main()
