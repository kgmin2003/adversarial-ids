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

Binary detection (benign vs. attack) on a random 20% sample of CIC-IDS2017
(422,489 train / 105,623 test flows after a stratified 80/20 split, 70 features). Full numbers are in
`reports/results.json` and the dashboard (`make dashboard`).

### 1. Clean test set (no attacker)

| Model | Accuracy | Precision | Recall | F1 |
|-------|---------:|----------:|-------:|---:|
| XGBoost | 0.999 | 0.996 | 0.999 | **0.998** |
| MLP | 0.974 | 0.877 | 0.992 | **0.931** |
| MLP + adversarial training | 0.862 | 0.567 | 0.980 | **0.719** |

### 2. Detection rate under evasion attacks

Share of real attack flows still flagged as malicious after the attacker
perturbs them (higher is better). 5,000 attack flows for the MLP attacks and
200 for HopSkipJump, which only sees XGBoost's predicted labels. The attacker
may change every feature except `destination_port`, within an L∞ budget ε on
[0, 1]-scaled features.

| Model | Attack | No attack | ε = 0.01 | ε = 0.05 | ε = 0.1 |
|-------|--------|----------:|---------:|---------:|--------:|
| MLP | FGSM (white-box) | 99.3% | 49.7% | 4.5% | 0.1% |
| MLP | PGD-40 (white-box) | 99.3% | 49.2% | 3.6% | **0.0%** |
| MLP + adversarial training | FGSM (white-box) | 98.1% | 98.1% | 97.7% | 97.6% |
| MLP + adversarial training | PGD-40 (white-box) | 98.1% | 98.1% | 97.7% | **97.4%** |
| XGBoost | HopSkipJump (black-box) | 100% | **0.0%** | 0.0% | 0.0% |

### Takeaways

- **Undefended, the neural detector breaks easily.** A white-box PGD attacker
  evades the MLP on half of all attack flows at ε = 0.01 and on every one at
  ε = 0.1.
- **PGD adversarial training (ε = 0.1) restores detection to ~97%** at every
  budget tested.
- **The cost is false alarms.** Clean precision drops from 0.88 to 0.57, so
  43% of alerts would be benign traffic. Next experiments: train at smaller ε,
  perturb only attack rows, and keep `destination_port` fixed during training,
  matching the threat model.
- **Near-perfect clean accuracy does not mean robust.** XGBoost (F1 0.998) is
  evaded on all 200 attack flows by a black-box attacker that only sees
  predicted labels. The median perturbation is 0.00002 in scaled units, far
  below the smallest budget, because tree splits sit at tiny scaled values.

### Caveat: ε is measured in scaled units, not real traffic units

Features are min–max scaled, and most are heavy-tailed, so most values sit
near 0 and a small ε can mean a large change in real units. For example,
0.0001 in scaled `flow_duration` is 12,000 µs. Perturbations are also not
constrained to be realizable: packet counts can become non-integers, and
derived features like `flow_bytess` are not recomputed. The XGBoost evasions
show this most clearly. Across the 200 adversarial flows, the median change is
1.8 forward packets (31%), 142 bytes of forward payload (64%) and 3,600% in
`flow_bytess`, and 175 of the 200 end up with a non-integer packet count.
These numbers measure robustness under this lab threat model, not against
realistic traffic manipulation. Adding feature-consistency constraints is on the roadmap.
