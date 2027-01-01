"""Generate synthetic Adoption Prediction-style data.

SYNTHETIC ONLY. Field names, ranges and code values match the Kaggle
Adoption Prediction train.csv schema so the training pipeline, notebook
and demo can run end-to-end before real data arrives. The generator
builds in plausible (not real-world) relationships so the model has
signal to learn: older age, higher fee, fewer photos, minor/serious
health issues and long descriptions of urgent cases raise the stay
probability. These relationships are INVENTED for pipeline testing --
real coefficients must be re-estimated on the real Kaggle data.

Usage:
  python scripts/generate_synthetic.py --n 2000 --out data/synthetic/train_synth.csv
  python scripts/generate_synthetic.py --n 500 --out data/synthetic/demo_pets.csv --demo
"""

from __future__ import annotations

import argparse
import random
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
DOG_NAMES = ["Buddy", "Max", "Luna", "Bella", "Rocky", "Milo", "Coco", "Oreo",
             "Simba", "Nala", "Tiger", "Mochi", "Kiki", "Bruno", "Daisy"]
CAT_NAMES = ["Mimi", "Luna", "Simba", "Nala", "Mochi", "Kiki", "Oreo", "Tiger",
             "Snow", "Ginger", "Pepper", "Tofu", "Miso", "Pudding", "Shadow"]
DESC_TEMPLATES = [
    "Friendly {kind} looking for a loving home. Good with people and loves to play.",
    "Quiet {kind} rescued from the streets. Needs a calm home and a little patience.",
    "Playful young {kind}, full of energy. Best with an active family and daily walks.",
    "Gentle senior {kind} who loves naps and cuddles. Low energy, big heart.",
    "Healthy {kind} ready for adoption. Vaccinated and sterilized.",
    "Shy {kind} at first, but very loyal once settled. Needs a quiet foster home.",
]


def _logit(p: float) -> float:
    return float(np.log(p / (1 - p)))


def generate(n: int, seed: int = SEED, demo: bool = False) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rnd = random.Random(seed)
    rows = []
    for i in range(n):
        pet_type = int(rng.choice([1, 2], p=[0.55, 0.45]))  # 1=Dog, 2=Cat
        age = int(rng.choice(
            [1, 2, 3, 4, 6, 8, 12, 18, 24, 36, 48, 60, 84, 120, 180],
            p=[.06, .08, .10, .08, .10, .08, .10, .08, .07, .07, .05, .04, .04, .03, .02]))
        breed1 = int(rng.integers(1, 308))
        breed2 = 0 if rng.random() < 0.7 else int(rng.integers(1, 308))
        health = int(rng.choice([1, 1, 1, 1, 2, 3, 0], p=[.55, .15, .10, .05, .06, .04, .05]))
        fee = int(rng.choice([0, 0, 50, 100, 150, 200, 300, 500],
                             p=[.35, .15, .10, .12, .10, .08, .06, .04]))
        photo = int(rng.choice([0, 1, 2, 3, 4, 5, 6, 8, 10, 12],
                               p=[.05, .08, .12, .15, .15, .13, .10, .08, .08, .06]))
        video = int(rng.choice([0, 0, 0, 1, 2], p=[.70, .10, .10, .06, .04]))
        # --- invented stay-risk logit (pipeline testing only) ---
        logit = -1.2
        logit += 0.012 * age
        logit += 0.002 * fee
        logit -= 0.12 * photo
        logit -= 0.25 * video
        logit += {1: 0.0, 2: 0.5, 3: 1.1, 0: 0.2}.get(health, 0.0)
        logit += 0.4 if breed1 in (205, 264, 179) else 0.0  # a few invented slow breeds
        logit += float(rng.normal(0, 0.7))
        p_stay = 1 / (1 + np.exp(-logit))
        # Ordered mapping from the same latent score to AdoptionSpeed 0-4,
        # so the synthetic label keeps a learnable (invented) signal.
        if logit < -1.8:
            speed = 0
        elif logit < -1.0:
            speed = 1
        elif logit < -0.4:
            speed = 2
        elif logit < 0.4:
            speed = 3
        else:
            speed = 4
        kind = "dog" if pet_type == 1 else "cat"
        name_pool = DOG_NAMES if pet_type == 1 else CAT_NAMES
        desc = rnd.choice(DESC_TEMPLATES).format(kind=kind)
        if health == 3:
            desc += " Needs regular vet visits and medication."
        rows.append({
            "PetID": f"SYNTH-{i:05d}",
            "Type": pet_type,
            "Name": rnd.choice(name_pool),
            "Age": age,
            "Breed1": breed1,
            "Breed2": breed2,
            "Gender": int(rng.choice([1, 2, 3], p=[.45, .45, .10])),
            "Color1": int(rng.integers(1, 8)),
            "Color2": int(rng.choice([0, 0, 2, 3, 5, 7], p=[.5, .1, .1, .1, .1, .1])),
            "Color3": 0,
            "MaturitySize": int(rng.choice([1, 2, 3, 4, 0], p=[.25, .35, .25, .10, .05])),
            "FurLength": int(rng.choice([1, 2, 3, 0], p=[.45, .35, .15, .05])),
            "Vaccinated": int(rng.choice([1, 2, 3], p=[.7, .2, .1])),
            "Dewormed": int(rng.choice([1, 2, 3], p=[.7, .2, .1])),
            "Sterilized": int(rng.choice([1, 2, 3], p=[.65, .25, .10])),
            "Health": health,
            "Quantity": int(rng.choice([1, 1, 1, 2, 3], p=[.7, .1, .05, .10, .05])),
            "Fee": fee,
            "State": int(rng.choice([41326, 41325, 41327, 41324, 41330, 41336],
                                    p=[.30, .20, .15, .15, .10, .10])),
            "RescuerID": f"R{rng.integers(1, 400):04d}",
            "VideoAmt": video,
            "PhotoAmt": photo,
            "Description": desc,
            "AdoptionSpeed": int(speed),
            "synthetic": True,
        })
    df = pd.DataFrame(rows)
    if demo:
        # Demo pets: keep only fields the frontend needs + keep the row id.
        pass
    return df


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    df = generate(args.n, seed=args.seed, demo=args.demo)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"wrote {len(df)} synthetic rows to {out} "
          f"(stay rate {(df['AdoptionSpeed'] >= 3).mean():.3f})")


if __name__ == "__main__":
    main()
