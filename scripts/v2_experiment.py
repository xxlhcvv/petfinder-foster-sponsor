"""Model v2 experiment (2027-01-01): fold-internal target encoding.

Question: does adding smoothed target encoding (TE) of the high-cardinality
fields Breed1 and State -- computed ONLY on each training fold, never on
the held-out fold -- improve the stay-risk model, especially for the
weakest segment (age 0-3 months, GroupKFold AUC 0.616, n=7,952)?

Why this direction first: the v1 pipeline one-hot-encodes only the top-40
breeds/states and throws the long tail into "Other", so rare breeds/states
carry no signal. TE keeps a per-category stay rate for every breed/state
while smoothing rare categories back toward the global mean, so it cannot
memorise a 3-pet breed. The features.py docstring previously claimed TE
was already in the pipeline -- it was not; this script is the first real
test of it, and the pipeline is unchanged until this experiment says it helps.

Design (leakage-safe):
- GroupKFold(5, groups=RescuerID), same splitter and LightGBM settings as
  scripts/train.py, so numbers are directly comparable to the v1 baseline
  (LightGBM GroupKFold ROC-AUC 0.6654, Top-20 18/20).
- TE is computed inside each fold from the training fold only:
  enc = (count * mean + m * global_mean) / (count + m), m = 50.
  Unseen categories in the test fold fall back to the global mean.
- Variants:
  A: baseline + TE(Breed1) + TE(State)
  B: A + log1p(Age) + Age x PhotoAmt (young pets have many photos but
     weak signal; the interaction lets the model use photo count
     differently by age)

Usage:
  .venv/bin/python scripts/v2_experiment.py
Outputs:
  outputs/v2_experiment.json -- per-variant OOF metrics (overall + 0-3m segment)
  (no model file is written; this is an experiment, not the v2 model)
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

from src.data import load_csv, make_stay_target
from src.features import build_model_pipeline, engineer
from src.model import compute_metrics, main_model, segment_metrics

TE_SMOOTHING = 50


def smoothed_te(train_series: pd.Series, y_train: pd.Series, m: int = TE_SMOOTHING):
    """Return (mapping dict, global mean) for smoothed target encoding."""
    global_mean = float(y_train.mean())
    stats = pd.DataFrame({"cat": train_series.values, "y": y_train.values})
    grouped = stats.groupby("cat")["y"].agg(["mean", "count"])
    enc = (grouped["count"] * grouped["mean"] + m * global_mean) / (grouped["count"] + m)
    return enc.to_dict(), global_mean


def apply_te(df: pd.DataFrame, y: pd.Series, splitter, groups) -> np.ndarray:
    """Out-of-fold LightGBM probabilities with TE(Breed1)+TE(State) added.

    TE columns are recomputed inside every fold from the training part only.
    """
    oof = np.zeros(len(df))
    for train_idx, test_idx in splitter.split(df, y, groups):
        tr, te = df.iloc[train_idx], df.iloc[test_idx]
        y_tr = y.iloc[train_idx]
        feats_tr, feats_te = tr.copy(), te.copy()
        for col, new in [("Breed1", "TE_Breed1"), ("State", "TE_State")]:
            mapping, gmean = smoothed_te(tr[col], y_tr)
            feats_tr[new] = tr[col].map(mapping).fillna(gmean)
            feats_te[new] = te[col].map(mapping).fillna(gmean)
        # TE columns must reach the model: append them to the numeric block
        # by stashing them in columns the preprocessor already treats as numeric.
        # Simplest leak-free route: add them to the engineered frame and let
        # a patched numeric list pick them up (see _run_variant).
        oof[test_idx] = _fit_predict(feats_tr, y_tr, feats_te)
    return oof


def _fit_predict(feats_tr, y_tr, feats_te):
    """Fit the standard pipeline on engineered train data, predict test data.

    TE columns ride along as extra numeric features: engineer() is applied
    first, then TE_* columns are re-attached (engineer keeps unknown columns).
    """
    import src.features as F

    tr = engineer(feats_tr)
    te = engineer(feats_te)
    extra = [c for c in feats_tr.columns if c.startswith("TE_")]
    # engineer() copies the frame, so TE columns survive it.
    assert all(c in tr.columns for c in extra), "TE columns lost in engineer()"
    pipe = build_model_pipeline(main_model())
    # Widen the numeric block to include TE columns by monkey-patching the
    # module-level NUMERIC list for this pipeline build only.
    orig_numeric = list(F.NUMERIC)
    F.NUMERIC = orig_numeric + extra
    try:
        pipe = build_model_pipeline(main_model())
        pipe.fit(tr, y_tr)
        return pipe.predict_proba(te)[:, 1]
    finally:
        F.NUMERIC = orig_numeric


def _run_variant(df, y, splitter, groups, label, use_te, use_interactions):
    """One GroupKFold OOF run for a variant. Returns metrics dict."""
    t0 = time.time()
    if not use_te:
        from scripts.train import cross_val_oof

        oof = cross_val_oof(df, y, main_model(), splitter, groups)
    else:
        df2 = df.copy()
        if use_interactions:
            df2["AgeLog"] = np.log1p(df2["Age"])
            df2["AgePhoto"] = df2["Age"] * df2["PhotoAmt"]
            # AgeLog / AgePhoto are also extra numeric columns: fold them into
            # the TE ride-along by prefixing them the same way.
            df2 = df2.rename(columns={"AgeLog": "TE_AgeLog", "AgePhoto": "TE_AgePhoto"})
        oof = apply_te(df2, y, splitter, groups)
    m = compute_metrics(y, oof)
    df2 = df.copy()
    df2["AgeBin"] = pd.cut(df2["Age"], bins=[-1, 3, 12, 36, 10_000],
                           labels=["0-3m", "3-12m", "1-3y", "3y+"])
    seg = {s["segment"]: s for s in segment_metrics(df2, y.values, oof, "AgeBin")}
    m["age_0_3m_auc"] = seg.get("0-3m", {}).get("roc_auc")
    m["age_0_3m_n"] = seg.get("0-3m", {}).get("n")
    m["runtime_seconds"] = round(time.time() - t0, 1)
    print(f"[{label}] {json.dumps(m, ensure_ascii=False)}", flush=True)
    return m


def main() -> None:
    df = load_csv("data/real/train.csv", mode="kaggle")
    df = engineer(df)
    y = make_stay_target(df)
    gkf = GroupKFold(n_splits=5)
    groups = df["RescuerID"]

    results = {"baseline_reference": {
        "note": "v1 LightGBM GroupKFold from outputs/metrics.json (train.py, 2026-12-31)",
        "roc_auc": 0.6654, "pr_auc": 0.6636, "brier": 0.2313,
        "top20_precision": 0.9, "top20_hits": 18, "age_0_3m_auc": 0.6159,
    }}
    results["variant_A_TE_breed_state"] = _run_variant(
        df, y, gkf, groups, "A TE(Breed1,State)", use_te=True, use_interactions=False)
    results["variant_B_TE_plus_age_interactions"] = _run_variant(
        df, y, gkf, groups, "B TE + Age interactions", use_te=True, use_interactions=True)

    out = Path("outputs/v2_experiment.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nWrote {out}")


if __name__ == "__main__":
    main()
