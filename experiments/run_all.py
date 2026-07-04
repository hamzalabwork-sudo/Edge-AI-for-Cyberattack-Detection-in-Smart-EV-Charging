"""Runs all PureChainShield experiments end-to-end."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from experiments import (
    run_ablation,
    run_blockchain_comparison,
    run_detection_performance,
    run_edge_performance,
    run_scalability,
    run_security_metrics,
)

SECTIONS = [
    ("Detection performance (Table IV)", run_detection_performance),
    ("Ablation study (Table VIII)", run_ablation),
    ("Blockchain comparison (Table V, X)", run_blockchain_comparison),
    ("Edge performance (Table II, VI)", run_edge_performance),
    ("Scalability (Table VII)", run_scalability),
    ("Security metrics (Sec. IV-D, IV-E)", run_security_metrics),
]


def main() -> None:
    for title, module in SECTIONS:
        print("=" * 70)
        print(title)
        print("=" * 70)
        module.main()
        print()


if __name__ == "__main__":
    main()
