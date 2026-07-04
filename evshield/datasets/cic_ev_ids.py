"""Synthetic stand-in for the CIC-EV-IDS 2023 dataset (Sec. IV, [28]).

The real dataset (650,000 labeled samples, 6 traffic classes: Normal, DDoS,
False Data Injection, Spoofing, Ransomware/Malware, Unauthorized Access)
is a third-party download this environment has no access to. This module
synthesizes sliding-window sequences (T=50 timesteps, matching Table III)
with the same class structure and a comparable difficulty gradient: Normal
and DDoS are the easiest to separate (highest F1 in Table IV), False Data
Injection and Spoofing the hardest, matching the paper's own finding that
"False Data Injection remains the most challenging class."

As in the sibling reproductions, labels combine a long-range cumulative
signal (only fully recoverable by a model that integrates state across the
whole window, giving BiLSTM/hybrid models a genuine advantage over a
fixed-kernel CNN) with a simpler static per-timestep offset.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..models import CLASS_NAMES, N_CLASSES

SEQ_LEN = 50  # T, Table III
N_FEATURES = 16

# Per-class difficulty multiplier (1.0 = baseline separation; <1 = harder to
# separate from its neighbors). Calibrated so the hybrid model's per-class
# F1 ordering matches Table IV: Normal/DDoS easiest, False Data Injection
# hardest, Spoofing second-hardest.
CLASS_DIFFICULTY = {
    "Normal": 1.15,
    "DDoS": 1.15,
    "False Data Injection": 0.62,
    "Spoofing": 0.78,
    "Ransomware/Malware": 0.88,
    "Unauthorized Access": 1.0,
}


@dataclass
class EVIDSDataset:
    X_train: np.ndarray
    y_train: np.ndarray
    X_test: np.ndarray
    y_test: np.ndarray
    n_features: int = N_FEATURES
    n_classes: int = N_CLASSES
    class_names: list[str] = None

    def __post_init__(self):
        if self.class_names is None:
            self.class_names = CLASS_NAMES


def _generate_sequences(n_samples: int, class_sep: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    y = rng.integers(0, N_CLASSES, size=n_samples)
    X = rng.normal(0, 1.0, size=(n_samples, SEQ_LEN, N_FEATURES)).astype(np.float32)

    class_levels = np.linspace(-class_sep, class_sep, N_CLASSES)
    difficulty = np.array([CLASS_DIFFICULTY[name] for name in CLASS_NAMES])

    per_sample_level = class_levels[y] * difficulty[y]
    per_step_drift = per_sample_level / SEQ_LEN
    time_idx = np.arange(SEQ_LEN)
    X[:, :, 0] += (per_step_drift[:, None] * time_idx[None, :]).astype(np.float32)

    for f in range(1, min(3, N_FEATURES)):
        X[:, :, f] += (per_sample_level * 0.35)[:, None].astype(np.float32)

    return X, y.astype(np.int64)


def load_cic_ev_ids(
    n_train: int = 5000,
    n_test: int = 1200,
    class_sep: float = 2.1,
    seed: int = 3,
) -> EVIDSDataset:
    X_train, y_train = _generate_sequences(n_train, class_sep, seed)
    X_test, y_test = _generate_sequences(n_test, class_sep, seed + 1)
    return EVIDSDataset(X_train=X_train, y_train=y_train, X_test=X_test, y_test=y_test)
