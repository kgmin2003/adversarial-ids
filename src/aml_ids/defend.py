"""Defense: adversarial training of the MLP, then re-run the same attacks.

Adversarial training mixes PGD-perturbed examples into every training batch so
the model learns a decision boundary that small perturbations cannot cross.

Usage:
    python -m aml_ids.defend
"""
from __future__ import annotations

import numpy as np
import torch

from aml_ids.attack import whitebox_attacks
from aml_ids.config import EPSILONS, MODELS_DIR, SMOKE
from aml_ids.evaluate import metrics, record
from aml_ids.models import make_art_mlp
from aml_ids.train import BATCH, EPOCHS, load_data

ROBUST_MLP_PATH = MODELS_DIR / "mlp_advtrained.pt"
TRAIN_EPS = max(EPSILONS)  # train against the strongest budget we evaluate


def adversarial_training(ds):
    from art.attacks.evasion import ProjectedGradientDescent
    from art.defences.trainer import AdversarialTrainer

    clf = make_art_mlp(ds.X_train.shape[1], ds.y_train)
    # Warm start on clean data so PGD has meaningful gradients from the first batch.
    clf.fit(ds.X_train, ds.y_train, nb_epochs=1 if SMOKE else 2, batch_size=BATCH)

    pgd = ProjectedGradientDescent(clf, eps=TRAIN_EPS, eps_step=TRAIN_EPS / 5, max_iter=2 if SMOKE else 10, verbose=False)
    trainer = AdversarialTrainer(clf, attacks=pgd, ratio=0.5)
    trainer.fit(ds.X_train, ds.y_train, nb_epochs=EPOCHS, batch_size=BATCH)

    torch.save(clf.model.state_dict(), ROBUST_MLP_PATH)
    pred = np.argmax(clf.predict(ds.X_test), axis=1)
    record("mlp_advtrained", "clean", metrics(ds.y_test, pred))
    return clf


def main() -> None:
    ds = load_data()
    robust = adversarial_training(ds)
    whitebox_attacks(robust, ds, model_name="mlp_advtrained")


if __name__ == "__main__":
    main()
