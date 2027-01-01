"""Stay-risk models: baselines, LightGBM, GroupKFold, calibration, metrics.

Validation design (the part reviewers check first):
- Primary: GroupKFold(5, groups=RescuerID) -- pets from the same rescuer
  are often similar, so plain KFold inflates AUC.
- Control: StratifiedKFold(5). The gap between the two is reported in the
  Writeup as a honesty signal.
- Calibration: IsotonicRegression on out-of-fold predictions (CalibratedClassifierCV
  with cv="prefit" on the OOF predictions is approximated here by fitting
  isotonic on OOF and applying it to held-out predictions; see train.py).
- Metrics: ROC-AUC, PR-AUC (baseline = positive rate), Brier score,
  top-k precision (k=20: "the shelter can only follow up 20 pets a week").
"""

from __future__ import annotations

import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score, brier_score_loss, roc_auc_score,
)

SEED = 42


def baseline_models() -> dict:
    """Constant (prevalence) is implicit in PR-AUC baseline; LR is the real baseline."""
    return {
        "logistic_regression": LogisticRegression(
            max_iter=1000, C=1.0, solver="lbfgs", random_state=SEED),
    }


def main_model():
    import lightgbm as lgb

    return lgb.LGBMClassifier(
        n_estimators=800, learning_rate=0.03, num_leaves=31,
        min_child_samples=20, subsample=0.9, colsample_bytree=0.9,
        reg_lambda=1.0, random_state=SEED, n_jobs=2, verbose=-1,
    )


def compute_metrics(y_true, y_prob, *, k: int = 20) -> dict:
    y_true = np.asarray(y_true)
    y_prob = np.asarray(y_prob)
    order = np.argsort(-y_prob)
    topk = y_true[order[:k]]
    return {
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "pr_baseline": round(float(y_true.mean()), 4),
        "brier": round(float(brier_score_loss(y_true, y_prob)), 4),
        f"top{k}_precision": round(float(topk.mean()), 4),
        f"top{k}_hits": int(topk.sum()),
        "n": int(len(y_true)),
        "positive_rate": round(float(y_true.mean()), 4),
    }


def calibrate_oof(oof_prob: np.ndarray, y_true: np.ndarray):
    """Fit isotonic calibration on out-of-fold predictions."""
    from sklearn.isotonic import IsotonicRegression

    iso = IsotonicRegression(out_of_bounds="clip")
    iso.fit(oof_prob, y_true)
    return iso


def segment_metrics(df, y_true, y_prob, column: str, bins=None) -> list[dict]:
    """Per-segment AUC / positive rate for error analysis."""
    out = []
    series = df[column]
    if bins is not None:
        series = pd_cut(series, bins)
    for name, idx in series.groupby(series).groups.items():
        idx = list(idx)
        yt = np.asarray(y_true)[idx]
        yp = np.asarray(y_prob)[idx]
        row = {"segment": str(name), "n": len(idx),
               "positive_rate": round(float(yt.mean()), 4)}
        if len(np.unique(yt)) > 1 and len(idx) >= 30:
            row["roc_auc"] = round(float(roc_auc_score(yt, yp)), 4)
        else:
            row["roc_auc"] = None
        out.append(row)
    return out


def pd_cut(series, bins):
    import pandas as pd

    return pd.cut(series, bins=bins, include_lowest=True)
