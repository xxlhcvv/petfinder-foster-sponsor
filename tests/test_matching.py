"""Matching formula tests, including Python <-> JS cross-language agreement.

Run:  pytest tests/test_matching.py
Node must be available for the JS comparison (node web/match.js).
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.matching import match_score  # noqa: E402

CASES = [
    # (needs, capability, urgency, weeks, min_weeks, family)
    ([0.5] * 8, [0.5] * 8, 0.5, 8, 8, {"has_young_children": False, "landlord_allows_pets": True, "experience": 0.5}),
    ([0.9, 0.8, 0.9, 0.95, 0.9, 0.9, 0.7, 0.8], [0.3, 0.3, 0.3, 0.2, 0.0, 0.9, 0.5, 0.3], 0.8, 4, 12,
     {"has_young_children": False, "landlord_allows_pets": True, "experience": 0.0}),
    ([0.2, 0.3, 0.2, 0.2, 0.2, 0.2, 0.3, 0.2], [0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9], 0.1, 26, 4,
     {"has_young_children": False, "landlord_allows_pets": True, "experience": 1.0}),
    ([0.5, 0.5, 0.5, 0.5, 0.5, 0.9, 0.5, 0.5], [0.5] * 8, 0.5, 8, 8, {"has_young_children": True, "landlord_allows_pets": True, "experience": 0.5}),
    ([0.5] * 8, [0.5] * 8, 0.5, 8, 8, {"has_young_children": False, "landlord_allows_pets": False, "experience": 0.5}),
    ([0.5, 0.5, 0.5, 0.95, 0.5, 0.5, 0.5, 0.5], [0.5] * 8, 0.5, 8, 8,
     {"has_young_children": False, "landlord_allows_pets": True, "experience": 0.0}),
    ([0.5] * 8, [0.5] * 8, 0.5, 2, 12, {"has_young_children": False, "landlord_allows_pets": True, "experience": 0.5}),
]


def test_perfect_match_scores_high():
    r = match_score([0.5] * 8, [0.5] * 8, 1.0, 8, 8, {})
    assert r["score"] == 100.0
    assert r["base_fit"] == 1.0


def test_vetoes():
    # Children + child-unsafe pet (child_safety need 0.9 > 0.5)
    r = match_score([0.5, 0.5, 0.5, 0.5, 0.5, 0.9, 0.5, 0.5], [0.5] * 8, 0.5, 8, 8,
                    {"has_young_children": True, "landlord_allows_pets": True, "experience": 0.5})
    assert r["vetoed"] and r["score"] == 0.0
    # Landlord ban
    r = match_score([0.5] * 8, [0.5] * 8, 0.5, 8, 8,
                    {"has_young_children": False, "landlord_allows_pets": False, "experience": 0.5})
    assert r["vetoed"]
    # No experience + high medical need
    r = match_score([0.5, 0.5, 0.5, 0.95, 0.5, 0.5, 0.5, 0.5], [0.5] * 8, 0.5, 8, 8,
                    {"has_young_children": False, "landlord_allows_pets": True, "experience": 0.0})
    assert r["vetoed"]
    # Too short a stay
    r = match_score([0.5] * 8, [0.5] * 8, 0.5, 2, 12, {})
    assert r["vetoed"]


def test_score_range_and_monotonicity():
    # Higher urgency raises the score, all else equal.
    low = match_score([0.5] * 8, [0.5] * 8, 0.1, 8, 8, {})
    high = match_score([0.5] * 8, [0.5] * 8, 0.9, 8, 8, {})
    assert 0 <= low["score"] <= high["score"] <= 100


def test_python_js_agree():
    """Run the same cases through web/match.js and compare scores."""
    root = Path(__file__).resolve().parents[1]
    js = (root / "web" / "match.js").read_text()
    def camel(fam):
        return {"hasYoungChildren": fam.get("has_young_children", False),
                "landlordAllowsPets": fam.get("landlord_allows_pets", True),
                "experience": fam.get("experience", 0.0)}

    cases_js = json.dumps([
        {"needs": c[0], "capability": c[1], "urgency": c[2],
         "weeks": c[3], "minWeeks": c[4], "family": camel(c[5])} for c in CASES])
    script = (
        js + "\n"
        f"const cases = {cases_js};\n"
        "console.log(JSON.stringify(cases.map(c => matchScore(c.needs, c.capability, c.urgency, c.weeks, c.minWeeks, c.family).score)));"
    )
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
    js_scores = json.loads(out.stdout)
    for case, js_score in zip(CASES, js_scores):
        py = match_score(case[0], case[1], case[2], case[3], case[4], case[5])
        assert abs(py["score"] - js_score) < 1e-6, (case, py["score"], js_score)
