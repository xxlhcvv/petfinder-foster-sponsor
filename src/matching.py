"""Foster matching score.

This module is the single source of truth for the matching formula.
web/match.js implements the EXACT same formula in JavaScript; the
cross-language test (tests/test_matching.py, run with node) checks that
Python and JS agree to within 1e-6 on a fixed set of cases.

Dimensions (8, each in [0, 1]) -- pet need n_p vs family capability h_f:
  0 energy        1 space         2 time          3 medical_care
  4 experience    5 child_safety  6 other_pets    7 budget

Weights: w = (0.15, 0.15, 0.20, 0.20, 0.10, 0.05, 0.05, 0.10), sum = 1.

  B(p, f) = 1 - sum_i w_i * |n_i - h_i|                     (base fit)
  U       = calibrated P(stay >= 31 days)                   (urgency, [0, 1])
  A       = min(1, foster_weeks / min_weeks_needed)         (availability)
  M       = 100 * V * B**0.5 * (0.6 + 0.4*U) * A**0.5       (final, 0-100)

V in {0, 1} is the hard veto. If any veto fires, M = 0 and the reason is
reported instead of a score:
  - children at home AND pet is not child-safe
  - landlord forbids pets
  - no experience AND pet medical need > 0.8
  - foster weeks < half the pet's minimum required weeks
"""

from __future__ import annotations

import math

DIMENSIONS = [
    "energy", "space", "time", "medical_care",
    "experience", "child_safety", "other_pets", "budget",
]
WEIGHTS = (0.15, 0.15, 0.20, 0.20, 0.10, 0.05, 0.05, 0.10)


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, float(x)))


def base_fit(needs: list[float], capability: list[float]) -> float:
    if len(needs) != 8 or len(capability) != 8:
        raise ValueError("needs and capability must each have 8 dimensions")
    return 1.0 - sum(
        w * abs(_clamp01(n) - _clamp01(h))
        for w, n, h in zip(WEIGHTS, needs, capability)
    )


def availability(foster_weeks: float, min_weeks_needed: float) -> float:
    if min_weeks_needed <= 0:
        return 1.0
    return min(1.0, max(0.0, foster_weeks) / min_weeks_needed)


def check_veto(
    needs: list[float],
    family: dict,
    foster_weeks: float,
    min_weeks_needed: float,
) -> str | None:
    """Return a veto reason string, or None if no veto fires.

    family: {"has_young_children": bool, "landlord_allows_pets": bool,
             "experience": float in [0, 1]}
    needs[5] is child_safety need (1 = must be child-safe);
    needs[3] is medical_care need.
    """
    if family.get("has_young_children") and needs[5] > 0.5:
        return "hard: home has young children, but this pet needs a child-free home"
    if not family.get("landlord_allows_pets", True):
        return "hard: landlord does not allow pets"
    if family.get("experience", 0.0) <= 0.05 and needs[3] > 0.8:
        return "hard: pet needs intensive medical care, but foster has no experience"
    if foster_weeks < 0.5 * min_weeks_needed:
        return "hard: foster stay is shorter than half the minimum this pet needs"
    return None


def match_score(
    needs: list[float],
    capability: list[float],
    urgency: float,
    foster_weeks: float,
    min_weeks_needed: float,
    family: dict | None = None,
) -> dict:
    """Full matching computation. Returns score (0-100) + components."""
    family = family or {}
    veto = check_veto(needs, family, foster_weeks, min_weeks_needed)
    b = base_fit(needs, capability)
    a = availability(foster_weeks, min_weeks_needed)
    u = _clamp01(urgency)
    if veto is not None:
        score = 0.0
    else:
        score = 100.0 * (b ** 0.5) * (0.6 + 0.4 * u) * (a ** 0.5)
    return {
        "score": round(score, 2),
        "base_fit": round(b, 4),
        "urgency": round(u, 4),
        "availability": round(a, 4),
        "vetoed": veto is not None,
        "veto_reason": veto,
        "contributions": [
            round(w * (1.0 - abs(_clamp01(n) - _clamp01(h))), 4)
            for w, n, h in zip(WEIGHTS, needs, capability)
        ],
    }


def explain_match(needs: list[float], capability: list[float], result: dict) -> dict:
    """Human-readable top-2 strengths / top-2 gaps, from per-dim contributions."""
    contribs = result["contributions"]
    order = sorted(range(8), key=lambda i: contribs[i], reverse=True)
    strengths = [
        {"dimension": DIMENSIONS[i], "contribution": contribs[i]}
        for i in order[:2]
    ]
    gaps = [
        {"dimension": DIMENSIONS[i], "contribution": contribs[i],
         "need": needs[i], "capability": capability[i]}
        for i in order[-2:]
    ]
    return {"strengths": strengths, "gaps": gaps}
