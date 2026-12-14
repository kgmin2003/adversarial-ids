"""Central paths and settings. Override any value with an environment variable."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
MODELS_DIR = ROOT / "models"
REPORTS_DIR = ROOT / "reports"
SQL_DIR = ROOT / "sql"

DB_PATH = Path(os.getenv("DB_PATH", ROOT / "ids.duckdb"))
RESULTS_PATH = REPORTS_DIR / "results.json"

# Fraction of rows loaded for modeling. SQL profiling always uses every row.
# 0.2 (~560k flows) fits comfortably in laptop memory; set SAMPLE_FRAC=1.0 for a full run.
SAMPLE_FRAC = float(os.getenv("SAMPLE_FRAC", "0.2"))

# SMOKE=1 shrinks epochs, trees and attack sizes so the whole pipeline runs in
# a couple of minutes. Used by `make check` to catch errors before a real run.
SMOKE = os.getenv("SMOKE", "0") == "1"
RANDOM_STATE = int(os.getenv("RANDOM_STATE", "42"))
TEST_SIZE = 0.2

# Attack budgets (inputs are scaled to [0, 1], so eps is a fraction of each feature's range).
EPSILONS = [0.01, 0.05, 0.1]

# Features an attacker realistically cannot change (protocol-level facts).
# Attacks leave these untouched via a perturbation mask.
IMMUTABLE_FEATURES = ["destination_port"]

for d in (PROCESSED_DIR, MODELS_DIR, REPORTS_DIR):
    d.mkdir(parents=True, exist_ok=True)
