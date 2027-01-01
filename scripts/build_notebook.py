"""Build notebooks/foster-sponsor.ipynb from the same src/ modules the
scripts use, so the notebook and the local pipeline cannot drift apart.

The notebook runs on SYNTHETIC data by default. To run it on real Kaggle
data, change DATA_PATH to /kaggle/input/... (see docs/kaggle-data-steps.md)
-- no other cell changes are needed.
"""

from __future__ import annotations

import nbformat as nbf
from pathlib import Path

nb = nbf.v4.new_notebook(metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                   "language_info": {"name": "python", "version": "3.12"}})

cells = [
    ("md", "# Foster Sponsor — stay-risk model\n\n**PetFinder.my AI Fur Good (Kaggle).** This notebook trains the stay-risk model behind the Foster Sponsor demo: P(AdoptionSpeed ≥ 3), i.e. the probability a pet is still waiting after 31 days.\n\n- **Data here: SYNTHETIC** (`data/synthetic/train_synth.csv`, schema-identical to the Kaggle Adoption Prediction train.csv). Swap `DATA_PATH` for the real Kaggle file to reproduce on real data — see `docs/kaggle-data-steps.md`.\n- No API keys, no absolute paths outside `/kaggle/input` / the repo, seed = 42 everywhere."),
    ("code", "import sys, json, time\nfrom pathlib import Path\nsys.path.insert(0, str(Path.cwd().parent))  # repo root when run from notebooks/\nimport pandas as pd, numpy as np\nfrom src.data import load_csv, describe, make_stay_target\nfrom src.features import engineer, build_model_pipeline\nfrom src.model import baseline_models, main_model, compute_metrics, calibrate_oof, segment_metrics\n\nDATA_PATH = '../data/synthetic/train_synth.csv'  # real data: '/kaggle/input/<dataset>/train.csv'\nMODE = 'synthetic'  # or 'kaggle'\nSEED = 42"),
    ("md", "## 1. Load + describe"),
    ("code", "df = load_csv(DATA_PATH, mode=MODE)\nprint(json.dumps(describe(df), indent=2))\ndf.head(3)"),
    ("md", "## 2. Target + leakage audit\n\nTarget `y = AdoptionSpeed >= 3`. `PetID` / `RescuerID` / raw `AdoptionSpeed` never enter the model (see `src/data.py: LEAKAGE_COLUMNS`)."),
    ("code", "from src.data import audit_leakage\nfrom src.features import NUMERIC, CATEGORICAL\ny = make_stay_target(df)\nprint('stay rate:', round(float(y.mean()), 4))\nprint('leakage in features:', audit_leakage(NUMERIC + CATEGORICAL))\ndf = engineer(df)"),
    ("md", "## 3. EDA (kept short: 4 plots' worth of tables)"),
    ("code", "print(df['AdoptionSpeed'].value_counts(normalize=True).sort_index())\nprint(df.groupby('Type')['Age'].median())\nprint(df.groupby(df['AdoptionSpeed'] >= 3)[['Age', 'Fee', 'PhotoAmt', 'VideoAmt']].median())"),
    ("md", "## 4. Validation: GroupKFold by rescuer (primary) vs StratifiedKFold (control)"),
    ("code", "from sklearn.model_selection import GroupKFold, StratifiedKFold\nfrom scripts.train import cross_val_oof\n# cross_val_oof lives in scripts/train.py and is imported here for reuse\ngkf = GroupKFold(n_splits=5)\nskf = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)\ngroups = df['RescuerID']\nlr_oof = cross_val_oof(df, y, baseline_models()['logistic_regression'], gkf, groups)\nlgb_oof = cross_val_oof(df, y, main_model(), gkf, groups)\nprint('LR GroupKFold:  ', compute_metrics(y, lr_oof))\nprint('LGBM GroupKFold:', compute_metrics(y, lgb_oof))"),
    ("md", "## 5. Calibration (isotonic on out-of-fold predictions)"),
    ("code", "iso = calibrate_oof(lgb_oof, y.values)\nlgb_cal = iso.predict(lgb_oof)\nprint('LGBM calibrated:', compute_metrics(y, lgb_cal))"),
    ("md", "## 6. Error analysis by segment"),
    ("code", "df['AgeBin'] = pd.cut(df['Age'], bins=[-1, 3, 12, 36, 10_000], labels=['0-3m', '3-12m', '1-3y', '3y+'])\nfor col in ['Type', 'Health', 'AgeBin']:\n    print(col, segment_metrics(df, y.values, lgb_cal, col))"),
    ("md", "## 7. Photo-ablation note (negative result, by design)\n\nPhotos are NOT scored by this model: the demo uses photos for display only. A photo-quality ablation (brightness / blur / subject share on a fixed 1,000-photo sample) is planned for model v2; if ΔAUC ≈ 0 it will be reported as a negative result and photo guidance will stay rule-based."),
    ("md", "## 8. Export demo data\n\nScores every pet, attaches need vectors / funding splits / explanations, and writes `web/public/data/pets.json` (synthetic only — the exporter refuses real data). Run from the repo root: `python scripts/export_demo.py`."),
    ("code", "# Run from the repo root, not from inside this notebook:\n#   python scripts/export_demo.py --data data/synthetic/demo_pets.csv --n 120\nprint('See scripts/export_demo.py — run it from the repo root.')"),
    ("md", "## 9. Reproducing\n\n- Environment: `pip install -r requirements.txt` (Python 3.12).\n- Seed 42 everywhere; LightGBM `n_jobs=2`, `deterministic` behaviour via fixed seed.\n- Runtime on 2,000 synthetic rows: ~30 s for the full training script (see `outputs/metrics.json`).\n- No secrets: this notebook contains no API keys or credentials."),
]

for kind, src in cells:
    nb.cells.append(nbf.v4.new_markdown_cell(src) if kind == "md" else nbf.v4.new_code_cell(src))

out = Path(__file__).resolve().parents[1] / "notebooks" / "foster-sponsor.ipynb"
out.parent.mkdir(parents=True, exist_ok=True)
nbf.write(nb, out)
print(f"wrote {out} ({len(nb.cells)} cells)")
