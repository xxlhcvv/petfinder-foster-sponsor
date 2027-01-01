# How to get the real Kaggle data (user does this themselves)

Muse does not log in to Kaggle or download data on the user's behalf.

1. Sign in to your own Kaggle account at kaggle.com.
2. Open the competition page: https://www.kaggle.com/competitions/petfinder-ai-fur-good
3. Read and accept the competition rules (required before data access).
   Confirm you meet the age requirement (18, or the age of majority where
   you live — see the rules page).
4. Go to the **Data** tab and associate / download the starter datasets:
   - PetFinder.my Adoption Prediction (`train.csv`, 14,993 rows)
   - PetFinder.my Pawpularity Contest (photos, ~1.04 GB — only needed for
     the photo-ablation experiment in model v2; the stay-risk model does
     not need it)
5. Place `train.csv` at `data/real/train.csv` in this repo
   (`data/real/` is git-ignored and must never be committed).
6. Run the same pipeline on real data:
   ```
   python scripts/train.py --data data/real/train.csv --mode kaggle
   ```
   Only the metrics in `outputs/metrics.json` change; the demo JSON stays
   synthetic (see DATA_NOTICE.md — the exporter refuses real rows).
7. In Kaggle, the same code runs as `notebooks/foster-sponsor.ipynb` with
   `DATA_PATH = '/kaggle/input/<dataset>/train.csv'`.
