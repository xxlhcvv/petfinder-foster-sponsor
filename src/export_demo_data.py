"""Pet need vectors + funding breakdown, derived deterministically from intake fields.

Need dimensions (8, [0, 1]): energy, space, time, medical_care,
experience, child_safety, other_pets, budget.
These are the pet-side vectors the browser matching code consumes.
They are computed from the pet's own attributes only -- no model output
is needed to build them, so the demo JSON can be regenerated offline.
"""

from __future__ import annotations

import math


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def pet_needs(pet: dict) -> list[float]:
    """Deterministic need vector from a pet record (dict or row)."""
    age = float(pet.get("Age", 12))
    # Puppies/kittens and young animals need more energy + time.
    young = _clamp01(1.0 - age / 36.0)
    energy = _clamp01(0.35 + 0.5 * young + (0.15 if pet.get("Type") == 1 else 0.0))
    # Larger maturity size -> more space.
    space = _clamp01(0.25 + 0.2 * float(pet.get("MaturitySize", 2)))
    time = _clamp01(0.35 + 0.45 * young)
    # Health: 1=Healthy, 2=Minor Injury, 3=Serious Injury; 0=unknown.
    health = int(pet.get("Health", 1) or 1)
    medical = {1: 0.2, 2: 0.6, 3: 0.95}.get(health, 0.35)
    if int(pet.get("Vaccinated", 1) or 1) != 1:
        medical = _clamp01(medical + 0.1)
    experience = _clamp01(0.2 + 0.5 * medical + 0.2 * young)
    # Child safety: older / calmer pets are safer; young energetic dogs need more care.
    child_safety = _clamp01(0.3 + 0.4 * young + (0.2 if pet.get("Type") == 1 else 0.0))
    other_pets = _clamp01(0.3 + 0.3 * (1 if int(pet.get("Quantity", 1) or 1) > 1 else 0))
    budget = _clamp01(0.2 + 0.5 * medical + 0.2 * (float(pet.get("Fee", 0) or 0) / 300.0))
    return [round(x, 3) for x in
            [energy, space, time, medical, experience, child_safety, other_pets, budget]]


def min_weeks_needed(pet: dict, stay_prob: float) -> int:
    """Minimum foster stay in weeks: longer for high stay-risk / medical pets."""
    base = 4
    if stay_prob >= 0.7:
        base = 12
    elif stay_prob >= 0.5:
        base = 8
    elif stay_prob >= 0.3:
        base = 6
    if int(pet.get("Health", 1) or 1) == 3:
        base += 4
    return base


def export_pets_json(pets: list[dict], path) -> dict:
    """Write the public demo dataset. Enforces the red line: the caller must
    pass synthetic pets only (records carry 'synthetic': True). Real Kaggle
    rows are rejected here, so they can never leak into web/public/data/."""
    from pathlib import Path
    import json

    for p in pets:
        if not p.get("synthetic"):
            raise ValueError("refusing to export non-synthetic pet data to the public demo")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "data_notice": "SYNTHETIC demo data. Not real PetFinder.my listings. See DATA_NOTICE.md.",
        "generated_by": "scripts/generate_synthetic.py + scripts/export_demo.py",
        "n_pets": len(pets),
        "pets": pets,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"path": str(path), "n_pets": len(pets)}


def funding_breakdown(pet: dict, stay_prob: float, tier_usd: float = 15.0) -> dict:
    """Monthly sponsorship split (USD, example amounts). Foster 50% / food 25% /
    medical 15% / transport 10%, tilted toward medical for unhealthy pets."""
    health = int(pet.get("Health", 1) or 1)
    medical_share = 0.15 + (0.25 if health == 3 else 0.10 if health == 2 else 0.0)
    foster_share = 0.50 - (medical_share - 0.15) * 0.5
    food_share = 0.25
    transport_share = round(1.0 - foster_share - food_share - medical_share, 2)
    return {
        "tier_usd": tier_usd,
        "foster": round(tier_usd * foster_share, 2),
        "food": round(tier_usd * food_share, 2),
        "medical": round(tier_usd * medical_share, 2),
        "transport": round(tier_usd * transport_share, 2),
        "note": "Example split. Real funds would be settled monthly to the shelter/rescuer with receipts.",
    }
