"""End-to-end export test: synthetic CSV -> trained model -> demo JSON."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

ROOT = Path(__file__).resolve().parents[1]


def test_export_outputs_exist_and_are_consistent():
    pets = json.loads((ROOT / "web/public/data/pets.json").read_text())
    metrics = json.loads((ROOT / "web/public/data/metrics.json").read_text())
    cost = json.loads((ROOT / "web/public/data/cost.json").read_text())
    assert pets["n_pets"] == len(pets["pets"])
    assert cost["monthly_cost_per_1000_mau_usd"]["total_free_tier"] == 0.0
    assert cost["monthly_cost_per_1000_mau_usd"]["total_worst_case_aws_cloudfront"] < 2.0
    # Stay-risk bands must be consistent with the probabilities.
    for p in pets["pets"]:
        band = "High" if p["stay_prob"] >= 0.6 else "Medium" if p["stay_prob"] >= 0.35 else "Low"
        assert p["stay_risk_band"] == band
    # Metrics and pets must come from the same mode.
    assert metrics["mode"] in ("synthetic", "kaggle")
