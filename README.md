# Foster Sponsor — AI foster matching + monthly sponsorship

**PetFinder.my AI Fur Good (Kaggle) · solo entry · synthetic demo, real-model pipeline**

For waiting shelter pets, find the foster home that fits — and let a sponsor
fund that one pet, every month, with the money split shown in the open.

- **Foster flow:** a 1-minute questionnaire → pets ranked by match score →
  pet detail (stay risk, why it may be waiting, funding split) → **simulated**
  checkout (labelled SIMULATED, no money moves) → a shareable monthly
  sponsorship card.
- **Shelter flow:** pets sorted by stay risk, so staff follow up where it matters.
- **Cost flow:** every 1,000 monthly active users costs **$0.00/month** on the
  free tier ($0.46 worst case on paid AWS pricing) — see `docs/cost-model.md`.

> **Synthetic demo data.** The public demo contains no real PetFinder.my
> listings and no real competition data. All pets, sponsors and donations in
> the demo are synthetic and labelled as such. See `DATA_NOTICE.md`.

## The ML, in one paragraph

Stay-risk model: **P(AdoptionSpeed ≥ 3)** — the probability a pet is still
waiting after 31 days. Features are intake-time only (age, breed, health,
fee, photo/video counts, description TF-IDF→SVD). Validated with
**GroupKFold by rescuer** (the same rescuer's pets never leak across folds),
with a StratifiedKFold control. Baseline Logistic Regression vs LightGBM,
isotonic calibration on out-of-fold predictions, and error analysis by
type / health / age / fee. Scores are **pre-computed offline**; the browser
only runs the 8-dimension matching formula, so there is no per-request
inference cost and the demo can be purely static.

### Measured results — REAL Kaggle data (2026-12-31, this is the number to quote)

Source: `data/real/train.csv` (14,993 rows, stay rate 49.7%). Headline model:
**LightGBM, GroupKFold by rescuer, isotonic-calibrated: ROC-AUC 0.668,
PR-AUC 0.656, Brier 0.228, Top-20 precision 1.00 (20/20).**

| Model / validation | ROC-AUC | PR-AUC | Brier | Top-20 precision |
|---|---|---|---|---|
| Logistic Regression — GroupKFold | 0.655 | 0.650 | 0.232 | 0.85 (17/20) |
| LightGBM — GroupKFold | 0.665 | 0.664 | 0.231 | 0.90 (18/20) |
| **LightGBM — GroupKFold, calibrated (headline)** | **0.668** | 0.656 | 0.228 | **1.00 (20/20)** |
| LightGBM — StratifiedKFold (control only, leakage-inflated) | 0.720 | 0.716 | 0.214 | 1.00 (20/20) |

Do **not** quote the Stratified 0.720 as the headline: it lets the same
rescuer's pets appear in both train and validation folds, inflating AUC by
+0.055. The Writeup and the demo model page lead with the GroupKFold
calibrated 0.668 and the Top-20 business metric instead.

Error analysis (calibrated GroupKFold OOF): weakest segment is age 0–3
months, AUC 0.616 (n = 7,952, 53% of the data); 1–3 years is strongest at
0.695. Health = serious injury shows AUC 0.849 but n = 34 — noise, never
cite it. Full segment table in `outputs/metrics.json`.

### Pipeline test — synthetic data (2026-12-31, numbers for testing only)

2,000 synthetic rows, stay rate 18.4%, seed 42, full `train.py` run ~32 s.
These numbers test the pipeline only — the synthetic relationships are
invented, so **never quote them as results**.

| Model / validation | ROC-AUC | PR-AUC | Brier | Top-20 precision |
|---|---|---|---|---|
| Logistic Regression — GroupKFold | 0.843 | 0.612 | 0.107 | 1.00 (20/20) |
| LightGBM — GroupKFold | 0.803 | 0.534 | 0.129 | 0.85 (17/20) |
| LightGBM — GroupKFold, calibrated | 0.809 | 0.526 | 0.114 | 0.90 (18/20) |
| LightGBM — StratifiedKFold (control) | 0.803 | 0.546 | 0.127 | 0.95 (19/20) |

PR-AUC baseline (positive rate) is 0.184. Honest note: on this synthetic
data the linear baseline beats LightGBM — the invented signal is mostly
linear. That is a property of the synthetic generator, not a claim about
real data; on the real Kaggle data both models must be re-compared.

Error analysis (calibrated LightGBM, GroupKFold OOF, on synthetic data):
segment ROC-AUCs are roughly 0.64–0.98 across age/health/fee bands, with
the weakest band being serious-injury pets (small n). On real data the
weakest real segment is 0–3 months (AUC 0.616, n = 7,952) — see the
real-data table above.

## Matching formula

8 dimensions — energy, space, time, medical_care, experience,
child_safety, other_pets, budget — weights
(0.15, 0.15, 0.20, 0.20, 0.10, 0.05, 0.05, 0.10).

```
B(p,f) = 1 - Σ wᵢ·|needᵢ − capabilityᵢ|
U      = calibrated stay-risk probability
A      = min(1, foster_weeks / min_weeks_needed)
M      = 100 · V · B^0.5 · (0.6 + 0.4·U) · A^0.5
```

`V ∈ {0,1}` is a hard veto (young children × child-unsafe pet; landlord
ban; no experience × intensive medical need; stay shorter than half the
minimum). A vetoed pet scores 0 and shows the reason instead of a score.
The formula lives in `src/matching.py` and identically in `web/match.js`;
`tests/test_matching.py` checks Python and JS agree to 1e-6.

## Run it locally

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
make train          # synthetic data → train → metrics + demo JSON (~35 s)
make test           # pytest (matching, schema, export)
cd web && python3 -m http.server 8000   # open http://localhost:8000/
```

Or step by step:

```bash
.venv/bin/python scripts/generate_synthetic.py --n 2000 --out data/synthetic/train_synth.csv
.venv/bin/python scripts/train.py --data data/synthetic/train_synth.csv --mode synthetic
.venv/bin/python scripts/export_demo.py --data data/synthetic/demo_pets.csv --n 120
```

## Use real Kaggle data

See `docs/kaggle-data-steps.md`. In short: the user downloads
`train.csv` themselves (after accepting the rules on Kaggle), puts it in
`data/real/` (git-ignored), and runs
`python scripts/train.py --data data/real/train.csv --mode kaggle`.
Only metrics change; the public demo JSON stays synthetic — the exporter
refuses real rows.

## Directory

```
src/                 data.py (schema + leakage audit), features.py, model.py,
                     explain.py (per-pet reasons), matching.py (formula),
                     export_demo_data.py (need vectors, funding, export guard)
scripts/             generate_synthetic.py, train.py, export_demo.py, build_notebook.py
web/                 index.html, app.js, match.js, styles.css,
                     public/data/{pets.json, metrics.json, cost.json}
notebooks/           foster-sponsor.ipynb (built from the same src/ modules)
tests/               test_matching.py (incl. Python↔JS), test_schema.py, test_export.py
docs/                kaggle-data-steps.md, cost-model.md, writeup-outline.md,
                     deployment.md, github-push-checklist.md
outputs/             metrics.json, model.joblib (local only, git-ignored via data/)
```

## Limitations

- All demo pets, sponsors and donations are synthetic; conversion rates are
  assumptions, not measured data; no real fundraising has been tested.
- Photos are 10 Unsplash illustrations downloaded into `web/public/images/` and served locally (no external image host), labelled as such — not real waiting pets.
- The stay-risk model is validated on the real Kaggle data (GroupKFold
  calibrated ROC-AUC 0.668, Top-20 20/20); the photo-ablation experiment
  and model v2 (target encoding, § scripts/v2_experiment.py) are in
  progress (Jan 23 – Feb 6 window, experiment started 2027-01-01).
- Sponsorship is simulated only; real money would need a payment provider,
  a legal entity and monthly settlement with receipts (see the Writeup outline).

## Compliance

- No scraping of PetFinder.my, no copying of live listings, no competition
  data in the public demo — see `DATA_NOTICE.md`.
- No API keys or credentials anywhere in the repo or notebook.
- Licence: MIT (see `LICENSE`). Winning submissions are open-sourced under
  MIT/Apache 2.0 (code) + CC BY 4.0 (docs) per competition rules.
