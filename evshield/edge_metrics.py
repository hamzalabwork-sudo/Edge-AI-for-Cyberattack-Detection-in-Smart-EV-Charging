"""Edge resource/latency model as a function of concurrent EV charging
sessions (Table II, VI), interpolated between the paper's own three
reported workload anchors (low/normal/peak). Consensus latency is
reported as workload-independent in the paper (320 ms flat).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# sessions -> (detection_latency_ms, edge_response_ms, cpu_pct, memory_gb, cloud_offload_pct)
_ANCHORS = [
    (200, 3.1, 3.8, 18, 1.9, 1.2),
    (500, 4.2, 5.1, 31, 2.8, 3.7),
    (1500, 7.8, 9.3, 74, 6.1, 5.1),
]
_SESSIONS = np.array([a[0] for a in _ANCHORS], dtype=float)
_DETECTION_MS = np.array([a[1] for a in _ANCHORS], dtype=float)
_RESPONSE_MS = np.array([a[2] for a in _ANCHORS], dtype=float)
_CPU_PCT = np.array([a[3] for a in _ANCHORS], dtype=float)
_MEMORY_GB = np.array([a[4] for a in _ANCHORS], dtype=float)
_CLOUD_OFFLOAD_PCT = np.array([a[5] for a in _ANCHORS], dtype=float)

CONSENSUS_LATENCY_MS = 320.0  # workload-independent (Table II)


@dataclass
class EdgeMetrics:
    sessions: int
    detection_latency_ms: float
    edge_response_ms: float
    cpu_pct: float
    memory_gb: float
    cloud_offload_pct: float
    consensus_latency_ms: float = CONSENSUS_LATENCY_MS

    @property
    def total_latency_ms(self) -> float:
        return self.detection_latency_ms + self.consensus_latency_ms


def metrics_at(sessions: int) -> EdgeMetrics:
    return EdgeMetrics(
        sessions=sessions,
        detection_latency_ms=float(np.interp(sessions, _SESSIONS, _DETECTION_MS)),
        edge_response_ms=float(np.interp(sessions, _SESSIONS, _RESPONSE_MS)),
        cpu_pct=float(np.interp(sessions, _SESSIONS, _CPU_PCT)),
        memory_gb=float(np.interp(sessions, _SESSIONS, _MEMORY_GB)),
        cloud_offload_pct=float(np.interp(sessions, _SESSIONS, _CLOUD_OFFLOAD_PCT)),
    )


def workload_sweep(session_counts: list[int]) -> list[EdgeMetrics]:
    return [metrics_at(n) for n in session_counts]
