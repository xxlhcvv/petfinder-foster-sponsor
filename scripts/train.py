"""Train the stay-risk model and write metrics + demo exports.

Usage (synthetic, default):
  python scripts/train.py --data data/synthetic/train_synth.csv --mode synthetic

Usage (real Kaggle data, after the user downloads it themselves):
  python scripts/train.py --data data/real/train.csv --mode kaggle

Outputs:
  outputs/metrics.json        -- GroupKFold + StratifiedKFold metrics, calibration
  outputs/segment_metrics.json -- error analysis by age / type / health / fee
  outputs/model.joblib        -- fitted pipeline (local only, never published)
  web/public/data/metrics.json -- metrics for the demo cost/model page
  (pets.json is written by scripts/export_demo.py, not here)
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold, StratifiedKFold

from src.data import describe, load_csv, make_stay_target
from src.features import build_model_pipeline, engineer
from src.model import baseline_models, calibrate_oof, compute_metrics, main_model, segment_metrics


def cross_val_oof(df: pd.DataFrame, y: pd.Series, estimator, splitter, groups=None):
    """Out-of-fold probabilities for one estimator / splitter."""
    oof = np.zeros(len(df))
    for train_idx, test_idx in splitter.split(df, y, groups):
        pipe = build_model_pipeline(estimator)
        pipe.fit(engineer(df.iloc[train_idx]), y.iloc[train_idx])
        oof[test_idx] = pipe.predict_proba(engineer(df.iloc[test_idx]))[:, 1]
    return oof


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--mode", choices=["synthetic", "kaggle"], default="synthetic")
    ap.add_argument("--out", default="outputs")
    args = ap.parse_args()
    t0 = time.time()

    df = load_csv(args.data, mode=args.mode)
    df = engineer(df)
    y = make_stay_target(df)
    print(json.dumps(describe(df), indent=2))

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    results: dict = {"mode": args.mode, "data": args.data, "seed": 42}

    # --- Logistic Regression baseline, GroupKFold ---
    gkf = GroupKFold(n_splits=5)
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    groups = df["RescuerID"]

    lr = baseline_models()["logistic_regression"]
    lr_oof_group = cross_val_oof(df, y, lr, gkf, groups)
    lr_oof_strat = cross_val_oof(df, y, lr, skf)
    results["logistic_regression_groupkfold"] = compute_metrics(y, lr_oof_group)
    results["logistic_regression_stratifiedkfold"] = compute_metrics(y, lr_oof_strat)

    # --- LightGBM, GroupKFold (primary) + Stratified (control) ---
    lgb = main_model()
    lgb_oof_group = cross_val_oof(df, y, lgb, gkf, groups)
    lgb_oof_strat = cross_val_oof(df, y, lgb, skf)
    results["lightgbm_groupkfold"] = compute_metrics(y, lgb_oof_group)
    results["lightgbm_stratifiedkfold"] = compute_metrics(y, lgb_oof_strat)

    # --- Calibration (isotonic on GroupKFold OOF) ---
    iso = calibrate_oof(lgb_oof_group, y.values)
    lgb_cal = iso.predict(lgb_oof_group)
    results["lightgbm_groupkfold_calibrated"] = compute_metrics(y, lgb_cal)
    results["calibration_note"] = (
        "Isotonic calibration fitted on GroupKFold out-of-fold predictions; "
        "final model for the demo is refit on all data and calibrated the same way."
    )

    # --- Error analysis (on calibrated GroupKFold OOF) ---
    df2 = df.copy()
    df2["AgeBin"] = pd.cut(df2["Age"], bins=[-1, 3, 12, 36, 10_000],
                           labels=["0-3m", "3-12m", "1-3y", "3y+"])
    segments = {}
    for col in ["Type", "Health", "AgeBin"]:
        segments[col] = segment_metrics(df2, y.values, lgb_cal, col)
    segments["FeeBin"] = segment_metrics(
        df2, y.values, lgb_cal, "Fee", bins=[-1, 0, 100, 300, 10_000])
    results["segments"] = segments

    # --- Final model on all data (for demo export) ---
    final_pipe = build_model_pipeline(main_model())
    final_pipe.fit(df, y)
    final_iso = calibrate_oof(
        lgb_oof_group, y.values)  # reuse OOF calibration (documented approximation)
    try:
        import joblib

        joblib.dump({"pipeline": final_pipe, "calibrator": final_iso},
                    out_dir / "model.joblib")
    except Exception as exc:  # joblib optional in minimal envs
        print(f"warning: could not save model.joblib: {exc}")

    results["runtime_seconds"] = round(time.time() - t0, 1)
    (out_dir / "metrics.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    # Metrics copy for the static demo. The notice must match the mode:
    # a kaggle-mode rerun must never resurrect the synthetic wording.
    notice = (
        "REAL Kaggle Adoption Prediction data, aggregate metrics only "
        "(n=14993, stay rate 0.497). Demo pet cards remain SYNTHETIC data; "
        "no real competition records are published in the demo."
        if args.mode == "kaggle" else
        "SYNTHETIC data metrics (pipeline test). Real-data metrics will replace these."
    )
    demo_metrics = {
        "data_notice": notice,
        "mode": args.mode,
        "lightgbm_groupkfold": results["lightgbm_groupkfold"],
        "lightgbm_groupkfold_calibrated": results["lightgbm_groupkfold_calibrated"],
        "logistic_regression_groupkfold": results["logistic_regression_groupkfold"],
        # Stratified control, labelled as leakage-inflated: shown on the
        # model page only as a control row, never as the headline.
        "lightgbm_stratifiedkfold_control": results["lightgbm_stratifiedkfold"],
        "segments": segments,
    }
    web_metrics = Path("web/public/data/metrics.json")
    web_metrics.parent.mkdir(parents=True, exist_ok=True)
    web_metrics.write_text(json.dumps(demo_metrics, indent=2, ensure_ascii=False),
                           encoding="utf-8")
    print(json.dumps(results, indent=2, ensure_ascii=False))
    print(f"\nDone in {results['runtime_seconds']}s. Metrics -> {out_dir / 'metrics.json'}")


if __name__ == "__main__":
    main()
