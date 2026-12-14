# Adversarially Robust AI Intrusion Detection

An AI-based network intrusion detector (IDS) that is trained on large-scale
network-flow data, then **attacked** with adversarial machine-learning
techniques and **hardened** against those attacks.

> Goal: show that a security AI can itself be made resistant to attack, and
> measure exactly how much robustness each defense buys.

## Pipeline

```
 raw CSVs ──► Parquet (compressed) ──► DuckDB (SQL) ──► features
                                                         │
          ┌──────────────────────────────────────────────┘
          ▼
   baseline models (XGBoost, PyTorch MLP)
          │
          ▼
   adversarial attacks (ART: FGSM, PGD, HopSkipJump)  ──► "how badly does it break?"
          │
          ▼
   defenses (adversarial training, input clipping)    ──► "how much do we recover?"
          │
          ▼
   reports/results.json ──► Streamlit dashboard
```

## Dataset

[CIC-IDS2017](https://www.unb.ca/cic/datasets/ids-2017.html) (also on Kaggle).
Labeled network flows: `BENIGN` plus attack classes (DDoS, PortScan, brute
force, web attacks, botnet, infiltration …).

Put the CSV files in `data/raw/`. They are **never committed** (see `.gitignore`).

### Low disk space?

`make ingest` converts each CSV to compressed Parquet one file at a time.
Run `python -m aml_ids.ingest --delete-csv` to remove each CSV right after
its Parquet copy is verified. Parquet is typically 5–10× smaller.
DuckDB then queries the Parquet files on disk without loading them into RAM.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -e .

make ingest      # CSV -> Parquet
make profile     # SQL data profiling report
make train       # baseline models
make attack      # adversarial evaluation
make defend      # adversarial training + re-evaluation
make dashboard   # open the Streamlit app
```

**Before any long run, run `make check`.** It runs every step (tests, SQL
profile, train, attack, defend) on 1% of the data with tiny settings in a few
minutes, and stops at the first error.

Modeling uses a 20% random sample by default (`SAMPLE_FRAC=0.2`, about 560k
flows), which fits in laptop memory. SQL profiling always uses all rows.
For a full run: `SAMPLE_FRAC=1.0 make train`.

## Project layout

```
adversarial-ids/
├── data/
│   ├── raw/            # original CSVs (git-ignored)
│   └── processed/      # Parquet files (git-ignored)
├── sql/                # DuckDB SQL: cleaning view + profiling queries
├── src/aml_ids/
│   ├── config.py       # paths and settings
│   ├── ingest.py       # CSV -> Parquet, low-disk mode
│   ├── db.py           # DuckDB connection + SQL runner
│   ├── features.py     # train/test split, scaling
│   ├── models.py       # XGBoost + PyTorch MLP
│   ├── train.py        # baseline training
│   ├── attack.py       # ART adversarial attacks
│   ├── defend.py       # adversarial training
│   └── evaluate.py     # metrics + results.json
├── app/dashboard.py    # Streamlit results dashboard
├── docs/threat_model.md# attacks/defenses mapped to NIST AI 100-2
├── notebooks/          # exploration
├── tests/              # pytest
├── models/  reports/   # outputs (git-ignored)
└── Makefile
```

## Threat model

See [`docs/threat_model.md`](docs/threat_model.md). The attacks and defenses
are mapped to the NIST AI 100-2 E2025 taxonomy of adversarial machine learning.

## Results

_To be filled in: clean accuracy, accuracy under attack, accuracy after defense._

| Model | Clean F1 | F1 under PGD | F1 after adv. training |
|-------|---------:|-------------:|-----------------------:|
| MLP   |          |              |                        |
| XGBoost |        |              |                        |
