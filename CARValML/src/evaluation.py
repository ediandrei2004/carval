"""
Shared evaluation protocol for every price model (XGBoost, NN, baselines).

- assign_split: a fixed train/val/test split keyed on the listing id, so it
  stays stable when the dataset grows (old rows never change bucket).
- price_metrics: MAE, RMSE, R², MAPE, MdAPE and hit rates within ±10% / ±20%.
- segment_table: the same metrics broken down by price band, make, age, ...
- mask_to_form: reproduce what the API sends — unknown features become NaN.

Rule: tune on "val", report on "test". Never choose anything by test score.
"""
import hashlib

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from .config import FORM_FEATURES, FORM_REQUIRED_FEATURES

SPLIT_FRACTIONS = {"train": 70, "val": 15, "test": 15}   # percent

PRICE_BANDS = [0, 10_000, 25_000, 50_000, 100_000, np.inf]
PRICE_BAND_LABELS = ["<10k", "10-25k", "25-50k", "50-100k", "100k+"]
AGE_BANDS = [-1, 2, 5, 10, 20, np.inf]
AGE_BAND_LABELS = ["0-2y", "3-5y", "6-10y", "11-20y", "20y+"]


def assign_split(ids: pd.Series) -> pd.Series:
    """Deterministic split from an md5 hash of each listing id."""
    def bucket(x) -> int:
        return int(hashlib.md5(str(x).encode("utf-8")).hexdigest(), 16) % 100

    b = ids.map(bucket)
    t, v = SPLIT_FRACTIONS["train"], SPLIT_FRACTIONS["val"]
    return pd.Series(
        np.where(b < t, "train", np.where(b < t + v, "val", "test")),
        index=ids.index,
    )


# what makes two ads the same car when there is no VIN: the audit's exact-twin key
CAR_KEY = ["manufacturer", "model", "model_version", "year", "engine_hp", "exterior_color", "mileage"]


def _real_vins(df: pd.DataFrame) -> pd.Series:
    """VINs worth grouping on; placeholders ("00000000000000000", "XXXXX…", short strings) → ""."""
    if "vin" not in df.columns:
        return pd.Series("", index=df.index)
    vin = df["vin"].astype(str).str.strip().str.upper().where(df["vin"].notna(), "")
    placeholder = (vin.str.fullmatch(r"(.)\1{5,}.*") | (vin.str.len() < 11)
                   | vin.str.contains(r"^0+$|X{5,}|\*{3,}", regex=True))
    return vin.where(~placeholder, "")


def car_groups(df: pd.DataFrame) -> pd.Series:
    """Group id per row: ads sharing a real VIN, or identical in CAR_KEY, are one car.
    The two links are chained (A and B share a VIN, B and C the key → one group), which
    is what the union-find below does. In the eu_v7 frame: 5,151 groups holding 11,415
    rows, the largest 17 ads of one car."""
    vins = _real_vins(df).to_numpy()
    keys = df[CAR_KEY].astype(str).agg("|".join, axis=1).to_numpy()
    parent = np.arange(len(df))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for values in (vins, keys):
        first = {}
        for i, v in enumerate(values):
            if v == "":
                continue
            if v in first:
                a, b = find(i), find(first[v])
                if a != b:
                    parent[max(a, b)] = min(a, b)
            else:
                first[v] = i
    return pd.Series([find(i) for i in range(len(df))], index=df.index)


def assign_split_by_car(df: pd.DataFrame) -> pd.Series:
    """The split of the group's smallest listing id, hashed exactly as `assign_split`
    does. A car with a single ad keeps the split it always had (its own id is the
    smallest); only twin groups move, and they move as a whole. 507 VINs sat on both
    sides of the eu_v7 split (1,201 rows): dealer re-posts in FR / BE / LU, or the same
    stock car listed twice. Needs the id, vin and CAR_KEY columns."""
    groups = car_groups(df)
    anchor = df["id"].astype(str).groupby(groups).transform("min")
    return assign_split(anchor)


def split_frame(df: pd.DataFrame, by_car: bool = False) -> pd.Series:
    return assign_split_by_car(df) if by_car else assign_split(df["id"])


def price_metrics(y_true, y_pred) -> dict:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    ape = np.abs(y_pred - y_true) / y_true
    return {
        "n": int(len(y_true)),
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(mean_squared_error(y_true, y_pred) ** 0.5),
        "r2": float(r2_score(y_true, y_pred)) if len(y_true) > 1 else float("nan"),
        "mape": float(ape.mean() * 100),
        "mdape": float(np.median(ape) * 100),
        "within_10": float((ape <= 0.10).mean() * 100),
        "within_20": float((ape <= 0.20).mean() * 100),
    }


def add_segments(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["price_band"] = pd.cut(out["price"], PRICE_BANDS, labels=PRICE_BAND_LABELS)
    out["age_band"] = pd.cut(out["car_age"], AGE_BANDS, labels=AGE_BAND_LABELS)
    out["generation_known"] = np.where(out["generation_id"] >= 0, "yes", "no")
    return out


def segment_table(df: pd.DataFrame, y_pred, by: str, min_n: int = 50) -> pd.DataFrame:
    """Metrics per value of `by` (segments smaller than min_n are dropped)."""
    tmp = df.assign(_pred=np.asarray(y_pred))
    rows = []
    for key, g in tmp.groupby(by, observed=True):
        if len(g) < min_n:
            continue
        rows.append({by: key, **price_metrics(g["price"], g["_pred"])})
    return pd.DataFrame(rows).sort_values("n", ascending=False).reset_index(drop=True)


def mask_to_form(X: pd.DataFrame, keep_optional: bool = True) -> pd.DataFrame:
    """
    What the API actually feeds the model: features the form can't provide are
    NaN (the pipeline imputers then fill median / most-frequent).
    keep_optional=False simulates a user who fills only make/model/year/mileage.
    """
    keep = FORM_FEATURES if keep_optional else FORM_REQUIRED_FEATURES
    out = X.copy()
    for col in out.columns:
        if col not in keep:
            out[col] = np.nan
    return out


# Optional form fields blanked together (the engine dropdown sets hp + liters).
DROPOUT_GROUPS = [
    ["engine_hp", "engine_liters", "hp_per_ton"],
    ["transmission"],
    ["drivetrain"],
    ["fuel_type"],
    ["exterior_color", "interior_color"],
    ["shape"],
]


def field_dropout(df: pd.DataFrame, p: float, seed: int = 42) -> pd.DataFrame:
    """
    Training-set augmentation: return df plus one extra copy in which each
    optional form-field group is blanked independently with probability p
    (numeric → NaN, categorical → "unknown"), so the model learns what a
    skipped field means. Only ever applied to training rows.
    """
    rng = np.random.default_rng(seed)
    copy = df.copy()
    for group in DROPOUT_GROUPS:
        cols = [c for c in group if c in copy.columns]
        if not cols:
            continue
        hit = rng.random(len(copy)) < p
        for col in cols:
            if pd.api.types.is_numeric_dtype(copy[col]):
                copy.loc[hit, col] = np.nan
            else:
                copy.loc[hit, col] = "unknown"
    return pd.concat([df, copy], ignore_index=True)
