"""Edge intelligence models (Sec. III-A): 1D-CNN, BiLSTM, and the proposed
hybrid 1D-CNN+BiLSTM 6-class intrusion detector.

Input is a sliding window of network-traffic feature vectors
X = {x_1, ..., x_T}, x_t in R^d (T=50 per Table III). The hybrid model
first extracts local spatial features via 1D-CNN convolutions, then feeds
the resulting feature-map sequence into a BiLSTM to capture temporal
dependencies, concatenating the final forward/backward hidden states
(Eq. 1) before a softmax classifier (Eq. 2). Hidden sizes are reduced from
a production-scale model to keep CPU training tractable for this
reproduction (see README).
"""
from __future__ import annotations

import numpy as np
import torch
import torch.nn as nn

CLASS_NAMES = ["Normal", "DDoS", "False Data Injection", "Spoofing", "Ransomware/Malware", "Unauthorized Access"]
N_CLASSES = len(CLASS_NAMES)


class CNNOnly(nn.Module):
    """Standalone 1D-CNN (Table VIII ablation row 1): spatial features only,
    no temporal modeling -- limited ability to capture long-range attack
    sequences (paper's own explanation for its lower accuracy)."""

    def __init__(self, n_features: int, n_classes: int = N_CLASSES, channels: int = 24):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv1d(n_features, channels, kernel_size=3, padding=1), nn.ReLU(),
            nn.Conv1d(channels, channels, kernel_size=3, padding=1), nn.ReLU(),
            nn.AdaptiveAvgPool1d(1),
        )
        self.fc = nn.Linear(channels, n_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h = self.net(x.transpose(1, 2)).squeeze(-1)
        return self.fc(h)


class BiLSTMOnly(nn.Module):
    """Standalone BiLSTM (Table VIII ablation row 2): bidirectional temporal
    modeling only, no CNN spatial feature extraction."""

    def __init__(self, n_features: int, n_classes: int = N_CLASSES, hidden: int = 32):
        super().__init__()
        self.lstm = nn.LSTM(n_features, hidden, num_layers=1, batch_first=True, bidirectional=True)
        self.fc = nn.Linear(hidden * 2, n_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        _, (h_n, _) = self.lstm(x)
        h = torch.cat([h_n[0], h_n[1]], dim=1)
        return self.fc(h)


class HybridCNNBiLSTM(nn.Module):
    """Proposed 1D-CNN+BiLSTM (Sec. III-A, Eq. 1): 1D-CNN local spatial
    features are concatenated onto the raw per-timestep features (rather
    than replacing them) before the BiLSTM, so the hybrid strictly has
    access to everything either standalone model sees plus the CNN's local
    patterns -- matching the paper's framing of the two components as
    complementary/"synergistic" rather than a pure pipeline. The BiLSTM's
    final forward/backward hidden states are concatenated (Eq. 1) before
    the softmax classifier (Eq. 2)."""

    def __init__(self, n_features: int, n_classes: int = N_CLASSES, cnn_channels: int = 24, hidden: int = 32):
        super().__init__()
        self.cnn = nn.Sequential(
            nn.Conv1d(n_features, cnn_channels, kernel_size=3, padding=1), nn.ReLU(),
            nn.Conv1d(cnn_channels, cnn_channels, kernel_size=3, padding=1), nn.ReLU(),
        )
        self.lstm = nn.LSTM(n_features + cnn_channels, hidden, num_layers=1, batch_first=True, bidirectional=True)
        self.fc = nn.Linear(hidden * 2, n_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: (batch, T, d) -> CNN over time -> (batch, T, cnn_channels), concatenated with raw x -> BiLSTM
        cnn_features = self.cnn(x.transpose(1, 2)).transpose(1, 2)
        combined_seq = torch.cat([x, cnn_features], dim=-1)
        _, (h_n, _) = self.lstm(combined_seq)
        combined = torch.cat([h_n[0], h_n[1]], dim=1)
        return self.fc(combined)


MODEL_REGISTRY = {"cnn": CNNOnly, "bilstm": BiLSTMOnly, "hybrid": HybridCNNBiLSTM}


def build_model(name: str, n_features: int, n_classes: int = N_CLASSES) -> nn.Module:
    return MODEL_REGISTRY[name](n_features, n_classes)


def flatten_params(model: nn.Module) -> np.ndarray:
    return np.concatenate([p.detach().cpu().numpy().ravel() for p in model.parameters()])


def train_model(
    model: nn.Module,
    X: np.ndarray,
    y: np.ndarray,
    epochs: int = 15,
    lr: float = 0.01,
    batch_size: int = 64,
    seed: int = 0,
) -> None:
    torch.manual_seed(seed)
    optim = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.CrossEntropyLoss()

    Xt = torch.as_tensor(X, dtype=torch.float32)
    yt = torch.as_tensor(y, dtype=torch.long)
    n = len(Xt)
    rng = np.random.default_rng(seed)

    model.train()
    for _ in range(epochs):
        perm = rng.permutation(n)
        for start in range(0, n, batch_size):
            idx = perm[start:start + batch_size]
            optim.zero_grad()
            loss = loss_fn(model(Xt[idx]), yt[idx])
            loss.backward()
            optim.step()


@torch.no_grad()
def evaluate_per_class(model: nn.Module, X: np.ndarray, y: np.ndarray, n_classes: int = N_CLASSES) -> dict:
    from sklearn.metrics import precision_recall_fscore_support

    model.eval()
    preds = model(torch.as_tensor(X, dtype=torch.float32)).argmax(dim=1).cpu().numpy()
    precision, recall, f1, _ = precision_recall_fscore_support(
        y, preds, labels=list(range(n_classes)), average=None, zero_division=0,
    )
    fpr = np.zeros(n_classes)
    for c in range(n_classes):
        fp = int(((preds == c) & (y != c)).sum())
        tn = int(((preds != c) & (y != c)).sum())
        fpr[c] = fp / (fp + tn) if (fp + tn) > 0 else 0.0

    accuracy = float((preds == y).mean())
    return {
        "accuracy": accuracy,
        "precision": precision, "recall": recall, "f1": f1, "fpr": fpr,
        "macro_precision": float(precision.mean()), "macro_recall": float(recall.mean()),
        "macro_f1": float(f1.mean()), "macro_fpr": float(fpr.mean()),
    }
