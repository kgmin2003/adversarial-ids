"""Model definitions: a PyTorch MLP (white-box, gradient attacks) and XGBoost (black-box attacks)."""
from __future__ import annotations

import numpy as np
import torch
from torch import nn
from xgboost import XGBClassifier


class MLP(nn.Module):
    def __init__(self, n_features: int, hidden: int = 128, n_classes: int = 2):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(n_features, hidden), nn.ReLU(), nn.Dropout(0.2),
            nn.Linear(hidden, hidden // 2), nn.ReLU(),
            nn.Linear(hidden // 2, n_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


def make_art_mlp(n_features: int, y_train: np.ndarray, lr: float = 1e-3):
    """Wrap a fresh MLP in an ART classifier so attacks and defenses can use it."""
    from art.estimators.classification import PyTorchClassifier

    model = MLP(n_features)
    # Class weights counter the benign/attack imbalance.
    counts = np.bincount(y_train, minlength=2).astype(np.float32)
    weights = torch.tensor(counts.sum() / (2 * counts), dtype=torch.float32)
    return PyTorchClassifier(
        model=model,
        loss=nn.CrossEntropyLoss(weight=weights),
        optimizer=torch.optim.Adam(model.parameters(), lr=lr),
        input_shape=(n_features,),
        nb_classes=2,
        clip_values=(0.0, 1.0),
    )


def make_xgb(y_train: np.ndarray) -> XGBClassifier:
    neg, pos = np.bincount(y_train, minlength=2)
    return XGBClassifier(
        n_estimators=300, max_depth=8, learning_rate=0.1,
        subsample=0.8, colsample_bytree=0.8,
        scale_pos_weight=neg / max(pos, 1),
        tree_method="hist", n_jobs=-1, eval_metric="logloss",
    )
