"""Turn the SQL `flows` view into model-ready numpy arrays.

All features are min-max scaled to [0, 1]. That gives the adversarial attacks a
meaningful, uniform budget: eps = 0.05 means "change any feature by at most 5%
of its observed range".
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler

from aml_ids.config import IMMUTABLE_FEATURES, RANDOM_STATE, SAMPLE_FRAC, TEST_SIZE

LABEL_COLS = ["attack_type", "is_attack"]


@dataclass
class Dataset:
    X_train: np.ndarray
    X_test: np.ndarray
    y_train: np.ndarray
    y_test: np.ndarray
    feature_names: list[str]
    scaler: MinMaxScaler

    @property
    def mutable_mask(self) -> np.ndarray:
        """1.0 where an attacker may perturb the feature, 0.0 where they may not."""
        return np.array([0.0 if f in IMMUTABLE_FEATURES else 1.0 for f in self.feature_names], dtype=np.float32)


def load_frame(con, sample_frac: float = SAMPLE_FRAC) -> pd.DataFrame:
    q = "SELECT * FROM flows"
    if sample_frac < 1.0:
        q += f" USING SAMPLE {sample_frac * 100:.4f} PERCENT (bernoulli, {RANDOM_STATE})"
    df = con.execute(q).df()
    num = df.columns.difference(LABEL_COLS)
    df[num] = df[num].astype(np.float32)  # halves memory vs float64
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Drop Inf/NaN rows, exact duplicates and constant columns."""
    feats = df.drop(columns=LABEL_COLS).select_dtypes(include="number")
    feats = feats.replace([np.inf, -np.inf], np.nan)
    keep = feats.notna().all(axis=1)
    feats, labels = feats[keep], df.loc[keep, LABEL_COLS]
    feats = feats.loc[:, feats.nunique() > 1]
    out = pd.concat([feats, labels], axis=1).drop_duplicates()
    return out


def build_dataset(df: pd.DataFrame) -> Dataset:
    df = clean(df)
    feature_names = [c for c in df.columns if c not in LABEL_COLS]
    X = df[feature_names].to_numpy(dtype=np.float32)
    y = df["is_attack"].to_numpy(dtype=np.int64)

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=TEST_SIZE, stratify=y, random_state=RANDOM_STATE
    )
    scaler = MinMaxScaler().fit(X_tr)
    X_tr = scaler.transform(X_tr).astype(np.float32)
    X_te = np.clip(scaler.transform(X_te), 0.0, 1.0).astype(np.float32)
    return Dataset(X_tr, X_te, y_tr, y_te, feature_names, scaler)
