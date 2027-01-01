"""Per-pet explanations for the stay-risk model.

Uses LightGBM's pred_contrib (SHAP-style contributions) to produce, for
each pet, the top-3 reasons it may wait a long time, in plain language.
The text is generated from feature names + direction, never from the
pet's description text, so it cannot leak personal details.
"""

from __future__ import annotations

import numpy as np

# Human-readable labels for the most influential raw features.
FEATURE_LABELS = {
    "Age": "older age",
    "Fee": "adoption fee",
    "PhotoAmt": "few photos",
    "VideoAmt": "no video",
    "DescLen": "short description",
    "Quantity": "arrived with siblings / in a group",
}


def top_contributions(model_pipeline, X_row, *, top_n: int = 3) -> list[dict]:
    """SHAP-style contributions for one row (already engineered)."""
    prep = model_pipeline.named_steps["prep"]
    clf = model_pipeline.named_steps["clf"]
    Xt = prep.transform(X_row)
    # LightGBM booster contributions; fall back to feature importances.
    try:
        contrib = clf.booster_.predict(Xt, pred_contrib=True)[0]
    except Exception:
        return []
    names = list(prep.get_feature_names_out())
    # Last column is the expected value; drop it.
    contribs = list(zip(names, contrib[:-1]))
    contribs.sort(key=lambda t: abs(t[1]), reverse=True)
    out = []
    for name, value in contribs[:top_n]:
        if abs(value) < 1e-4:
            continue
        short = name.split("__")[-1]
        label = FEATURE_LABELS.get(short, short)
        out.append({
            "feature": short,
            "label": label,
            "direction": "increases wait" if value > 0 else "decreases wait",
            "contribution": round(float(value), 4),
        })
    return out


def plain_language_reasons(contribs: list[dict]) -> list[str]:
    reasons = []
    for c in contribs:
        if c["direction"] == "increases wait":
            reasons.append(f"This pet may wait longer because of {c['label']}.")
        else:
            reasons.append(f"{c['label'].capitalize()} works in this pet's favour.")
    return reasons
