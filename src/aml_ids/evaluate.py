"""Metrics and a single results.json that the dashboard reads."""
from __future__ import annotations

import json
from datetime import datetime, timezone

import numpy as np
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

from aml_ids.config import RESULTS_PATH


def metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
    }


def detection_rate_on_attacks(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Share of real attacks still caught (the number an attacker wants to drive to 0)."""
    attacks = y_true == 1
    return round(float((y_pred[attacks] == 1).mean()), 4) if attacks.any() else float("nan")


def record(model: str, scenario: str, values: dict) -> None:
    """Upsert one (model, scenario) row in results.json."""
    rows = json.loads(RESULTS_PATH.read_text()) if RESULTS_PATH.exists() else []
    rows = [r for r in rows if not (r["model"] == model and r["scenario"] == scenario)]
    rows.append({
        "model": model, "scenario": scenario, **values,
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    RESULTS_PATH.write_text(json.dumps(rows, indent=2))
    print(f"[{model} | {scenario}] {values}")
