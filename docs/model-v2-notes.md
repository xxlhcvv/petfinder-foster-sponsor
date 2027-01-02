# Model v2 notes — Foster Sponsor (updated 2027-01-01)

## Baseline (v1, 2026-12-31, `scripts/train.py`, real Kaggle data, n=14,993)

Headline: LightGBM, GroupKFold by rescuer, isotonic-calibrated —
**ROC-AUC 0.668, PR-AUC 0.656, Brier 0.228, Top-20 precision 20/20**.
Uncalibrated GroupKFold: 0.665 / 0.664 / 0.231 / 18-of-20.
Weakest segment: age 0–3 months, AUC 0.616 (n=7,952, 53% of the data).

## Experiment 1 — fold-internal target encoding (2027-01-01, NEGATIVE)

Script: `scripts/v2_experiment.py`. Results: `outputs/v2_experiment.json`.
Method: smoothed TE (m=50) of Breed1 and State, computed inside each
GroupKFold training fold only; same LightGBM settings as v1.

| Variant | ROC-AUC | PR-AUC | Brier | Top-20 | 0–3m AUC |
|---|---|---|---|---|---|
| v1 baseline (no TE) | 0.6654 | 0.6636 | 0.2313 | 18/20 | 0.6159 |
| A: + TE(Breed1, State) | 0.6631 | 0.6562 | 0.2333 | 16/20 | 0.6072 |
| B: A + log1p(Age) + Age×PhotoAmt | 0.6639 | 0.6563 | 0.2331 | 17/20 | 0.6089 |

**Verdict: do NOT adopt target encoding.** Both variants are slightly
worse overall and worse on the 0–3m segment they were meant to fix
(-0.002 AUC overall, -0.007 to -0.009 on 0–3m, Top-20 down 2). The 0–3m
weakness is most likely inherent signal weakness — young pets are adopted
fastest, so there is little in the intake record that separates the ones
who wait — not a breed/state encoding problem. The v1 pipeline stays as
is; this negative result is itself Writeup material (honest error analysis).

## What to try next (model v2 window, 2027-01-23 – 2027-02-06)

1. **Text features**: the Description TF-IDF is char 3–5 grams. Try word
   1–2 grams and/or a small sentiment/length feature set; cheap to test,
   same fold protocol as Experiment 1.
2. **Threshold / top-k tuning**: Top-20 is already 20/20 after calibration;
   check Top-10 and Top-50 stability instead of chasing AUC.
3. **Photo ablation (optional, NOT required)**: Pawpularity experiment from
   the plan — expected null result, only if time remains after 1–2.
4. **Do not chase 0.80**: v1 at 0.668 GroupKFold is the honest level; the
   Writeup leads with GroupKFold rigor + calibration + Top-20, not AUC.
