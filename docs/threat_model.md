# Threat model

Terminology follows **NIST AI 100-2 E2025, _Adversarial Machine Learning: A
Taxonomy and Terminology of Attacks and Mitigations_** (predictive-AI section).

## System under attack

A binary classifier that labels each network flow as `BENIGN` or `ATTACK`.
It sits in a security operations pipeline; flows labeled `ATTACK` raise an alert.

## Attacker

| NIST dimension      | This project |
|---------------------|--------------|
| AI system type      | Predictive AI (tabular classifier) |
| Lifecycle stage     | Deployment (evasion), Training (poisoning, stretch goal) |
| Attacker goal       | **Integrity violation**: get malicious flows classified as benign |
| Attacker capability | Modifies only their own traffic; bounded change per feature (eps) |
| Attacker knowledge  | White-box (MLP: gradients known) and black-box (XGBoost: labels only) |

### Realism constraints

Network features are not pixels; an attacker cannot set arbitrary values.

- Features are scaled to [0, 1]; perturbations are bounded by `eps` (L-inf).
- `destination_port` is immutable: changing it would change the attack itself.
- **Known limitation / future work:** inter-feature consistency is not enforced
  (e.g. `flow_bytes_s` should equal total bytes / duration). Adding a projection
  step that repairs dependent features would make the attacks more realistic.

## Attacks implemented

| Attack | NIST class | Knowledge | File |
|--------|-----------|-----------|------|
| FGSM (targeted → benign) | Evasion | White-box | `attack.py` |
| PGD (targeted → benign)  | Evasion | White-box | `attack.py` |
| HopSkipJump              | Evasion | Black-box, decision-based | `attack.py` |
| Label-flip poisoning     | Poisoning | Training-data access | _stretch goal_ |

## Defenses implemented

| Defense | Targets | File |
|---------|---------|------|
| PGD adversarial training | Evasion | `defend.py` |
| Input clipping to valid range | Evasion | `features.py` |
| Feature squeezing / detector  | Evasion | _stretch goal_ |
| Data sanitization (outlier filtering) | Poisoning | _stretch goal_ |

## Metric

**Detection rate on attacks** = share of truly malicious flows still flagged
after perturbation. Reported for each attack and budget `eps`, before and after
defense, alongside clean precision, recall and F1 (a defense that ruins clean
accuracy is not a defense).
