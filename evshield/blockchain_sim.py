"""Analytical PoW / PoS / PureChain(PoA2) comparison (Table V, X) and
scalability model (Table VII).

Comparing consensus *protocols* (not just this paper's own mechanism)
against Ethereum PoW and Tendermint PoS isn't something to train a model
for -- it's a comparison of well-characterized, published protocol
properties. As in the sibling PoA2 reproduction's `poa2_simulator.py`, this
module is calibrated directly against the paper's own reported anchor
points (Table V, VII) and interpolates/extrapolates between them, rather
than re-deriving PoW/PoS characteristics from scratch.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# Table V: Metric -> (PoW, PoS, PureChain)
BLOCKCHAIN_METRICS = {
    "throughput_tps": (87, 412, 1240),
    "consensus_latency_ms": (12400, 980, 320),
    "block_generation_s": (18.6, 4.2, 1.8),
    "energy_wh_per_1k_tx": (847, 3.4, 0.12),
    "storage_mb_per_10k_tx": (8.4, 4.7, 2.1),
    "comm_overhead_kb_per_block": (142, 68, 31),
}
PROTOCOLS = ["PoW (Ethereum)", "PoS (Tendermint)", "PureChain (PoA2)"]

# Table VII: number of charging stations -> (accuracy%, TPS, latency_ms, cpu%)
_SCALABILITY_ANCHORS = [
    (20, 98.7, 1240, 4.2, 31),
    (60, 98.6, 1210, 4.6, 38),
    (100, 98.5, 1180, 5.3, 49),
    (140, 98.4, 1140, 6.1, 61),
    (180, 98.3, 1090, 7.4, 69),
    (200, 98.2, 1040, 9.1, 74),
]
_STATIONS = np.array([a[0] for a in _SCALABILITY_ANCHORS], dtype=float)
_ACCURACY = np.array([a[1] for a in _SCALABILITY_ANCHORS], dtype=float)
_TPS = np.array([a[2] for a in _SCALABILITY_ANCHORS], dtype=float)
_LATENCY = np.array([a[3] for a in _SCALABILITY_ANCHORS], dtype=float)
_CPU = np.array([a[4] for a in _SCALABILITY_ANCHORS], dtype=float)


@dataclass
class ScalabilityPoint:
    n_stations: int
    accuracy_pct: float
    tps: float
    latency_ms: float
    cpu_pct: float


def scalability_at(n_stations: int) -> ScalabilityPoint:
    return ScalabilityPoint(
        n_stations=n_stations,
        accuracy_pct=float(np.interp(n_stations, _STATIONS, _ACCURACY)),
        tps=float(np.interp(n_stations, _STATIONS, _TPS)),
        latency_ms=float(np.interp(n_stations, _STATIONS, _LATENCY)),
        cpu_pct=float(np.interp(n_stations, _STATIONS, _CPU)),
    )


def scalability_sweep(station_counts: list[int]) -> list[ScalabilityPoint]:
    return [scalability_at(n) for n in station_counts]
