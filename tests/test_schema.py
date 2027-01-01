"""Schema + demo-export tests."""

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.data import SCHEMA, audit_leakage, load_csv, make_stay_target, validate_schema  # noqa: E402
from src.export_demo_data import export_pets_json, pet_needs  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def test_synthetic_schema_matches_kaggle():
    df = load_csv(ROOT / "data/synthetic/train_synth.csv", mode="synthetic")
    assert validate_schema(df) == []
    assert set(SCHEMA) <= set(df.columns)
    y = make_stay_target(df)
    assert set(y.unique()) <= {0, 1}
    assert 0.05 < y.mean() < 0.4


def test_leakage_audit():
    assert audit_leakage(["PetID", "Age", "Fee"]) == ["PetID"]
    assert audit_leakage(["Age", "Fee", "PhotoAmt"]) == []


def test_pet_needs_vector():
    needs = pet_needs({"Age": 2, "Type": 1, "MaturitySize": 3, "Health": 1,
                       "Vaccinated": 1, "Quantity": 1, "Fee": 0})
    assert len(needs) == 8
    assert all(0.0 <= v <= 1.0 for v in needs)


def test_demo_export_rejects_real_data(tmp_path):
    pets = [{"id": "REAL-1", "synthetic": False, "name": "X"}]
    with pytest.raises(ValueError, match="refusing to export non-synthetic"):
        export_pets_json(pets, tmp_path / "pets.json")


def test_demo_pets_json_is_synthetic_and_complete():
    data = json.loads((ROOT / "web/public/data/pets.json").read_text())
    assert data["data_notice"].startswith("SYNTHETIC")
    assert data["n_pets"] == len(data["pets"]) >= 50
    for p in data["pets"]:
        assert p["synthetic"] is True
        assert len(p["needs"]) == 8
        assert 0.0 <= p["stay_prob"] <= 1.0
        assert p["stay_risk_band"] in ("Low", "Medium", "High")
        assert set(p["funding"]) >= {"foster", "food", "medical", "transport"}


def test_metrics_json_present():
    m = json.loads((ROOT / "web/public/data/metrics.json").read_text())
    assert "lightgbm_groupkfold" in m
    assert 0.5 < m["lightgbm_groupkfold"]["roc_auc"] <= 1.0
