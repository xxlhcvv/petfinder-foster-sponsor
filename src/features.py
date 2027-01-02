"""Feature pipeline for the stay-risk model.

Features (all available at intake time, no future information):
- numeric: Age, PhotoAmt, VideoAmt, Quantity, Fee, Description length/words
- categorical: Type, Breed1 (top-40 + other), MaturitySize, FurLength,
  Vaccinated, Dewormed, Sterilized, Health, State (top-40 + other),
  Color1 count, is-purebred flag
- text: Description TF-IDF (char 3-5 grams) -> TruncatedSVD 64 dims
- target encoding (model v2 experiment only, scripts/v2_experiment.py):
  smoothed TE of Breed1/State, computed inside each CV fold from the
  training fold only. NOT in this pipeline yet -- the features.py docstring
  previously claimed it was; see the v2 experiment for the verdict.

The pipeline is a single sklearn Pipeline so the Kaggle Notebook can
fit / predict with the same object that is exported for the demo.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

NUMERIC = ["Age", "PhotoAmt", "VideoAmt", "Quantity", "Fee",
           "DescLen", "DescWords"]
CATEGORICAL = ["Type", "Breed1Top", "MaturitySize", "FurLength",
               "Vaccinated", "Dewormed", "Sterilized", "Health",
               "StateTop", "IsPurebred", "HasName", "IsFree",
               "HasPhoto", "HasVideo"]
TEXT = "Description"

TOP_BREEDS = 40
TOP_STATES = 40


def engineer(df: pd.DataFrame) -> pd.DataFrame:
    """Add derived columns. Pure function of one row's intake fields."""
    df = df.copy()
    df["Description"] = df["Description"].fillna("")
    df["DescLen"] = df["Description"].str.len()
    df["DescWords"] = df["Description"].str.split().str.len().fillna(0)
    df["Breed1Top"] = df["Breed1"].where(
        df["Breed1"].isin(df["Breed1"].value_counts().head(TOP_BREEDS).index), "Other")
    df["StateTop"] = df["State"].where(
        df["State"].isin(df["State"].value_counts().head(TOP_STATES).index), "Other")
    df["IsPurebred"] = (df["Breed2"] == 0).astype(int)
    df["HasName"] = df["Name"].notna().astype(int)
    df["IsFree"] = (df["Fee"] == 0).astype(int)
    df["HasPhoto"] = (df["PhotoAmt"] > 0).astype(int)
    df["HasVideo"] = (df["VideoAmt"] > 0).astype(int)
    df["Age"] = df["Age"].clip(lower=0)
    # OneHotEncoder requires uniform types per column: cast all categoricals to str.
    for c in CATEGORICAL:
        df[c] = df[c].astype(str)
    return df


def build_preprocessor() -> ColumnTransformer:
    numeric_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    categorical_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore")),
    ])
    text_pipe = Pipeline([
        ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5),
                                  max_features=5000, min_df=3)),
        ("svd", TruncatedSVD(n_components=64, random_state=42)),
    ])
    return ColumnTransformer([
        ("num", numeric_pipe, NUMERIC),
        ("cat", categorical_pipe, CATEGORICAL),
        ("txt", text_pipe, TEXT),
    ])


def build_model_pipeline(estimator) -> Pipeline:
    """Preprocessor + estimator, as one fit/predict object."""
    return Pipeline([("prep", build_preprocessor()), ("clf", estimator)])
