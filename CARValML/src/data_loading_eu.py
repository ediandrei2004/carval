"""
EU data loader / normalizer for the AutoScout24 dataset.

Unlike the US `cars_raw.csv` (which stores engine/mpg as free text and needs the
FeatureEngineer transformer to parse them), the AutoScout24 dump already ships
structured columns: power_hp, cylinders_volume_cc, co2, fuel consumption, etc.
So normalization here is mostly:

  1. rename/select the columns we care about
  2. derive `year` from registration_date (production_year is only ~19% populated)
  3. turn booleans into 0/1
  4. parse the equipment_* stringified lists into option counts
  5. attach generation features via the existing ground-truth lookup

The result is a clean, model-ready EU frame with one row per listing.
"""
import ast
from pathlib import Path
from datetime import datetime

import numpy as np
import pandas as pd

from .generation_detection import apply_generation_lookup

DATA_DIR = Path(__file__).resolve().parents[1] / "data"

# equipment columns hold stringified python lists like "['ABS', 'Airbag', ...]"
_EQUIPMENT_COLS = [
    "equipment_comfort",
    "equipment_entertainment",
    "equipment_extra",
    "equipment_safety",
]

# boolean-ish columns we coerce to 0/1
_BOOL_COLS = [
    "had_accident",
    "has_full_service_history",
    "non_smoking",
    "seller_is_dealer",
    "has_particle_filter",
    "is_used",
]


UNKNOWN = "unknown"
UNKNOWN_FILL_COLS = ["transmission", "drivetrain", "fuel_type", "body_type",
                     "exterior_color", "interior_color"]
_MISSING_TOKENS = ["nan", "None", "", "null"]


def _parse_equipment_list(val) -> int:
    """Count items in a stringified list cell; 0 for empty / malformed."""
    if not isinstance(val, str) or not val.strip():
        return 0
    try:
        parsed = ast.literal_eval(val)
        return len(parsed) if isinstance(parsed, (list, tuple)) else 0
    except (ValueError, SyntaxError):
        return 0


def _year_from_registration(series: pd.Series) -> pd.Series:
    """registration_date is 'YYYY-MM-DD' for ~99.8% of rows."""
    dt = pd.to_datetime(series, errors="coerce")
    return dt.dt.year


def load_eu_data(
    filename: str = "autoscout24_dataset_20251108.csv",
    price_min: float = 500,
    price_max: float = 500_000,
    mileage_max: float = 500_000,
) -> pd.DataFrame:
    """
    Load and normalize the AutoScout24 EU dataset into a clean training frame.

    Price ceiling defaults to 500k (vs the US loader's 150k) because the dataset
    is premium-heavy (Porsche is the #2 make) — a 150k cap would silently censor
    a large slice of the distribution.
    """
    path = DATA_DIR / "raw" / filename
    df = pd.read_csv(path, low_memory=False)
    df.columns = [c.strip() for c in df.columns]

    # ── core renames → align with the rest of the pipeline ──────────────────────
    # generation lookup expects a `manufacturer` column
    df = df.rename(columns={
        "make": "manufacturer",
        "mileage_km_raw": "mileage",
        "power_hp": "engine_hp",
        "power_kw": "engine_kw",
        "drive_train": "drivetrain",
        "fuel_category": "fuel_type",
        "body_color": "exterior_color",
        "upholstery_color": "interior_color",
    })

    # ── derive year ─────────────────────────────────────────────────────────────
    df["year"] = _year_from_registration(df["registration_date"])
    # month of first registration: tells generations apart in a changeover year
    df["reg_month"] = pd.to_datetime(df["registration_date"], errors="coerce").dt.month
    # fall back to production_year where registration is missing
    df["year"] = df["year"].fillna(pd.to_numeric(df["production_year"], errors="coerce"))

    # ── numeric coercion ────────────────────────────────────────────────────────
    for col in ["price", "year", "mileage", "engine_hp", "engine_kw",
                "cylinders", "cylinders_volume_cc", "nr_seats", "nr_doors",
                "nr_prev_owners", "co2_emission_grper_km", "fuel_cons_comb_l100_km",
                "weight_kg"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # engine displacement in liters from cc
    df["engine_liters"] = (df["cylinders_volume_cc"] / 1000).round(1)

    # ── string cleanup ──────────────────────────────────────────────────────────
    for col in ["manufacturer", "model", "transmission", "drivetrain",
                "fuel_type", "body_type", "exterior_color", "interior_color"]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    # missing descriptive values → one explicit category, the same token the
    # API's imputer produces for a blank form field (see build_preprocessor)
    for col in UNKNOWN_FILL_COLS:
        if col in df.columns:
            df[col] = df[col].replace(_MISSING_TOKENS, UNKNOWN)

    # ── booleans → 0/1 ──────────────────────────────────────────────────────────
    for col in _BOOL_COLS:
        if col in df.columns:
            df[col] = (
                df[col]
                .map({True: 1, False: 0, "True": 1, "False": 0, "true": 1, "false": 0})
                .fillna(0)
                .astype(int)
            )

    # ── equipment lists → option counts ─────────────────────────────────────────
    for col in _EQUIPMENT_COLS:
        if col in df.columns:
            short = col.replace("equipment_", "") + "_count"
            df[short] = df[col].map(_parse_equipment_list)
    count_cols = [c.replace("equipment_", "") + "_count"
                  for c in _EQUIPMENT_COLS if c in df.columns]
    df["total_options"] = df[count_cols].sum(axis=1) if count_cols else 0

    # ── filters ─────────────────────────────────────────────────────────────────
    current_year = datetime.now().year
    df = df.dropna(subset=["price", "year", "mileage", "manufacturer", "model"])
    df = df[(df["price"] > price_min) & (df["price"] < price_max)]
    df = df[(df["mileage"] >= 0) & (df["mileage"] < mileage_max)]
    df = df[(df["year"] >= 1980) & (df["year"] <= current_year + 1)]
    df = df[df["manufacturer"].str.len() > 0]
    df = df[df["model"].str.lower() != "nan"]

    # drop obvious duplicate listings
    dedupe_cols = ["manufacturer", "model", "year", "mileage", "price", "engine_hp"]
    df = df.drop_duplicates(subset=[c for c in dedupe_cols if c in df.columns])

    df["year"] = df["year"].astype(int)

    # ── generation features (reuses the German-trio ground-truth lookup) ────────
    df = apply_generation_lookup(df)
    df["model_gen"] = df["model_family"] + "_gen" + df["generation_id"].astype(str)

    # ── engineered ──────────────────────────────────────────────────────────────
    df["car_age"] = (current_year - df["year"]).clip(lower=0)
    df["km_per_year"] = df["mileage"] / df["car_age"].replace(0, 1)

    return df.reset_index(drop=True)


if __name__ == "__main__":
    frame = load_eu_data()
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 200)

    print(f"\nClean EU frame: {len(frame):,} rows  ×  {frame.shape[1]} cols\n")

    cols = [
        "manufacturer", "model", "model_family", "generation_id", "year",
        "mileage", "engine_hp", "engine_liters", "fuel_type", "transmission",
        "had_accident", "has_full_service_history", "nr_prev_owners",
        "seller_is_dealer", "total_options", "price",
    ]
    cols = [c for c in cols if c in frame.columns]
    print(frame[cols].head(10).to_string(index=False))

    print("\n-- coverage --")
    print(f"generation matched: {(frame['generation_id'] >= 0).mean()*100:.1f}%")
    print(f"price  median ${frame['price'].median():,.0f}   "
          f"p95 ${frame['price'].quantile(0.95):,.0f}   max ${frame['price'].max():,.0f}")
    print(f"options median {frame['total_options'].median():.0f}   "
          f"max {frame['total_options'].max():.0f}")


def load_eu_enriched(rules: int = 1, **kwargs) -> pd.DataFrame:
    """load_eu_data + what each car IS: taxonomy (brand tier, model line, segment,
    variant tier; `rules` = the badge-rule version, see src/taxonomy.py) and real
    generations. Needed by eu_v4 and later."""
    from .generations import assign_generations
    from .taxonomy import apply_taxonomy
    return assign_generations(apply_taxonomy(load_eu_data(**kwargs), rules=rules))
