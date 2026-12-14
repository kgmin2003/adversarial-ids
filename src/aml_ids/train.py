"""Train baseline detectors and save them with the prepared dataset.

Usage:
    python -m aml_ids.train
"""
from __future__ import annotations

import joblib
import numpy as np
import torch

from aml_ids.config import MODELS_DIR, SMOKE
from aml_ids.db import connect
from aml_ids.evaluate import metrics, record
from aml_ids.features import Dataset, build_dataset, load_frame
from aml_ids.models import make_art_mlp, make_xgb

DATA_PATH = MODELS_DIR / "dataset.joblib"
MLP_PATH = MODELS_DIR / "mlp.pt"
XGB_PATH = MODELS_DIR / "xgb.json"

EPOCHS, BATCH = (1, 1024) if SMOKE else (10, 1024)


def prepare_data() -> Dataset:
    con = connect()
    ds = build_dataset(load_frame(con))
    joblib.dump(ds, DATA_PATH)
    print(f"train={ds.X_train.shape}  test={ds.X_test.shape}  features={len(ds.feature_names)}")
    return ds


def load_data() -> Dataset:
    return joblib.load(DATA_PATH)


def load_mlp(ds: Dataset):
    clf = make_art_mlp(ds.X_train.shape[1], ds.y_train)
    clf.model.load_state_dict(torch.load(MLP_PATH))
    clf.model.eval()
    return clf


def load_xgb(ds: Dataset):
    xgb = make_xgb(ds.y_train)
    xgb.load_model(XGB_PATH)
    return xgb


def train_mlp(ds: Dataset):
    clf = make_art_mlp(ds.X_train.shape[1], ds.y_train)
    clf.fit(ds.X_train, ds.y_train, nb_epochs=EPOCHS, batch_size=BATCH)
    torch.save(clf.model.state_dict(), MLP_PATH)
    pred = np.argmax(clf.predict(ds.X_test), axis=1)
    record("mlp", "clean", metrics(ds.y_test, pred))
    return clf


def train_xgb(ds: Dataset):
    xgb = make_xgb(ds.y_train)
    if SMOKE:
        xgb.set_params(n_estimators=20)
    xgb.fit(ds.X_train, ds.y_train)
    xgb.save_model(XGB_PATH)
    record("xgboost", "clean", metrics(ds.y_test, xgb.predict(ds.X_test)))
    return xgb


def main() -> None:
    ds = prepare_data()
    train_xgb(ds)
    train_mlp(ds)


if __name__ == "__main__":
    main()
