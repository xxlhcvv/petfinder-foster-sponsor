"""Export the public demo dataset (SYNTHETIC ONLY).

Reads the synthetic demo CSV, scores every pet with the trained model
(or, if no model exists yet, with the synthetic generator's implied
stay probability approximated from the trained pipeline -- see below),
attaches need vectors, funding breakdowns and explanations, and writes
web/public/data/pets.json via src.export_demo_data.export_pets_json,
which REFUSES non-synthetic records.

Usage:
  python scripts/generate_synthetic.py --n 2000 --out data/synthetic/train_synth.csv
  python scripts/train.py --data data/synthetic/train_synth.csv --mode synthetic
  python scripts/export_demo.py --data data/synthetic/demo_pets.csv --n 120
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import joblib
import pandas as pd

from src.data import load_csv, make_stay_target
from src.explain import plain_language_reasons, top_contributions
from src.export_demo_data import (
    export_pets_json, funding_breakdown, min_weeks_needed, pet_needs,
)
from src.features import engineer

# Local illustration photos, downloaded once from Unsplash (Unsplash License:
# free to use, no attribution required) into web/public/images/ so the demo
# is fully self-contained. The demo labels every photo "illustration, not the
# real pet". Never point photo_url at an external host again.
DOG_PHOTOS = [
    "public/images/1543466835-00a7907e9de1.jpg",
    "public/images/1583511655857-d19b40a7a54e.jpg",
    "public/images/1552053831-71594a27632d.jpg",
    "public/images/1568572933382-74d440642117.jpg",
    "public/images/1592194996308-7b43878e84a6.jpg",
]
CAT_PHOTOS = [
    "public/images/1514888286974-6c03e2ca1dba.jpg",
    "public/images/1533738363-b7f9aef128ce.jpg",
    "public/images/1596854407944-bf87f6fdd49e.jpg",
    "public/images/1573865526739-10659fec78a5.jpg",
    "public/images/1495360010541-f48722b34f7d.jpg",
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--n", type=int, default=120)
    ap.add_argument("--model", default="outputs/model.joblib")
    ap.add_argument("--out", default="web/public/data/pets.json")
    args = ap.parse_args()

    df = load_csv(args.data, mode="synthetic")
    df = df.head(args.n).copy()
    bundle = joblib.load(args.model)
    pipe, calibrator = bundle["pipeline"], bundle["calibrator"]
    X = engineer(df)
    raw_prob = pipe.predict_proba(X)[:, 1]
    stay_prob = calibrator.predict(raw_prob)

    pets = []
    for i, (_, row) in enumerate(df.iterrows()):
        rec = row.to_dict()
        p = float(stay_prob[i])
        needs = pet_needs(rec)
        contribs = top_contributions(pipe, X.iloc[[i]])
        pets.append({
            "id": str(rec["PetID"]),
            "synthetic": True,
            "name": str(rec["Name"]),
            "type": "Dog" if int(rec["Type"]) == 1 else "Cat",
            "age_months": int(rec["Age"]),
            "breed": f"Breed {int(rec['Breed1'])}",
            "gender": {1: "Male", 2: "Female", 3: "Mixed"}.get(int(rec["Gender"]), "Unknown"),
            "health": {0: "Unknown", 1: "Healthy", 2: "Minor injury", 3: "Serious injury"}.get(int(rec["Health"]), "Unknown"),
            "fee_usd": int(rec["Fee"]),
            "photo_count": int(rec["PhotoAmt"]),
            "description": str(rec["Description"]),
            "photo_url": (DOG_PHOTOS if int(rec["Type"]) == 1 else CAT_PHOTOS)[i % 5],
            "stay_prob": round(p, 4),
            "stay_risk_band": "High" if p >= 0.6 else "Medium" if p >= 0.35 else "Low",
            "needs": needs,
            "min_weeks": min_weeks_needed(rec, p),
            "funding": funding_breakdown(rec, p),
            "reasons": plain_language_reasons(contribs)[:3],
            "sponsored_count": int(i % 4),  # synthetic social proof, labelled in UI
        })
    result = export_pets_json(pets, args.out)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
