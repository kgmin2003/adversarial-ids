"""Evasion attacks: disguise malicious flows so the detector labels them BENIGN.

Threat model (see docs/threat_model.md):
  * The attacker only perturbs their own malicious traffic (rows with is_attack = 1).
  * Perturbations are bounded (L-inf <= eps on [0, 1]-scaled features).
  * Immutable features (config.IMMUTABLE_FEATURES) are masked out.

  MLP     -> white-box gradient attacks (FGSM, PGD), targeted at class 0 (benign).
  XGBoost -> black-box decision attack (HopSkipJump): only sees predicted labels.

Usage:
    python -m aml_ids.attack
"""
from __future__ import annotations

import numpy as np

from aml_ids.config import EPSILONS, RANDOM_STATE, SMOKE
from aml_ids.evaluate import detection_rate_on_attacks, record
from aml_ids.train import load_data, load_mlp, load_xgb

N_WHITEBOX = 200 if SMOKE else 5000   # attack samples for FGSM / PGD
N_BLACKBOX = 10 if SMOKE else 200      # HopSkipJump is query-heavy; keep this small on a laptop
HSJ_ITER, HSJ_EVAL, HSJ_INIT = (2, 100, 10) if SMOKE else (20, 1000, 100)
PGD_ITER = 5 if SMOKE else 40


def attack_rows(ds, n: int) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(RANDOM_STATE)
    idx = np.flatnonzero(ds.y_test == 1)
    idx = rng.choice(idx, size=min(n, len(idx)), replace=False)
    return ds.X_test[idx], ds.y_test[idx]


def full_mask(ds, X: np.ndarray) -> np.ndarray:
    """Per-row copy of the mutable-feature mask (ART wants a writable float array)."""
    return np.tile(ds.mutable_mask.astype(np.float32), (len(X), 1))


def benign_target(n: int) -> np.ndarray:
    y = np.zeros((n, 2), dtype=np.float32)
    y[:, 0] = 1.0
    return y


def whitebox_attacks(clf, ds, model_name: str = "mlp") -> None:
    from art.attacks.evasion import FastGradientMethod, ProjectedGradientDescent

    X, y = attack_rows(ds, N_WHITEBOX)
    mask = full_mask(ds, X)
    clean_pred = np.argmax(clf.predict(X), axis=1)
    record(model_name, "attack_rows_clean", {"detection_rate": detection_rate_on_attacks(y, clean_pred)})

    for eps in EPSILONS:
        attacks = {
            "fgsm": FastGradientMethod(clf, eps=eps, targeted=True),
            "pgd": ProjectedGradientDescent(
                clf, eps=eps, eps_step=eps / 10, max_iter=PGD_ITER, targeted=True, verbose=False
            ),
        }
        for name, atk in attacks.items():
            X_adv = atk.generate(X, y=benign_target(len(X)), mask=mask)
            pred = np.argmax(clf.predict(X_adv), axis=1)
            record(model_name, f"{name}_eps{eps}", {
                "detection_rate": detection_rate_on_attacks(y, pred),
                "eps": eps,
            })


def blackbox_attack(xgb, ds) -> None:
    from art.attacks.evasion import HopSkipJump
    from art.estimators.classification import XGBoostClassifier

    clf = XGBoostClassifier(model=xgb, nb_features=ds.X_train.shape[1], nb_classes=2, clip_values=(0.0, 1.0))
    X, y = attack_rows(ds, N_BLACKBOX)
    mask = full_mask(ds, X)
    record("xgboost", "attack_rows_clean", {"detection_rate": detection_rate_on_attacks(y, xgb.predict(X))})

    hsj = HopSkipJump(clf, targeted=False, norm=np.inf, max_iter=HSJ_ITER, max_eval=HSJ_EVAL, init_eval=HSJ_INIT, verbose=False)
    X_adv = hsj.generate(X, mask=mask)
    linf = np.abs(X_adv - X).max(axis=1)

    # HopSkipJump minimizes perturbation size rather than respecting a fixed budget,
    # so report detection under each eps: an evasion only counts if it fits the budget.
    evaded = xgb.predict(X_adv) == 0
    for eps in EPSILONS:
        success = evaded & (linf <= eps)
        record("xgboost", f"hopskipjump_eps{eps}", {
            "detection_rate": round(float(1 - success.mean()), 4),
            "eps": eps,
            "median_linf": round(float(np.median(linf)), 4),
        })


def main() -> None:
    ds = load_data()
    whitebox_attacks(load_mlp(ds), ds)
    blackbox_attack(load_xgb(ds), ds)


if __name__ == "__main__":
    main()
