# src/config.py

from dataclasses import dataclass, replace
from typing import List, Dict, Optional
import os
import shutil

# Train on the GPU when there is one (RTX 5060 Ti here: ~3.6x faster than the CPU
# for these models, and it keeps the CPU free). Override with CARVAL_DEVICE=cpu.
# CPU and GPU results differ slightly, so report every thesis number from one device.
DEVICE = os.environ.get("CARVAL_DEVICE") or ("cuda" if shutil.which("nvidia-smi") else "cpu")


@dataclass
class TrainingConfig:
    """
    All settings needed to train one 'generation' (version) of a model.
    """
    target: str
    numeric_features: List[str]
    categorical_features: List[str]
    test_size: float
    random_state: int
    model_type: str              # "xgboost" or "random_forest"
    model_params: Dict
    log_target: bool = True      # whether to apply log1p on the target (price)
    version_tag: Optional[str] = None  # manually set version name (e.g. "v1")
    # missing values: numeric NaN goes straight to XGBoost (it learns where
    # unknowns belong), categorical NaN becomes "unknown" instead of the most
    # frequent value (which turned a blank drivetrain into "4WD")
    native_missing: bool = False
    # train on an extra copy of the training rows with optional form fields
    # blanked, each group independently with this probability (None = off)
    field_dropout: Optional[float] = None
    # training weight of the 2025 German ads, the market the app prices in (None = every ad counts the same)
    german_2025_weight: Optional[float] = None
    # price-range model: XGBoost learns these quantiles of the log price at once
    # (src/ranges.py calibrates the bands); None = ordinary single-value model
    quantiles: Optional[List[float]] = None
    # priced datasets to train on (src/data_sources.py); None = the original
    # AutoScout24-only loader, age counted from the calendar year (eu_v1 … eu_v5)
    sources: Optional[tuple] = None
    # monotone constraints on numeric features: {"mileage": -1} = the price never rises
    # with more km, whatever the data says for a thin car (needs native_missing, so the
    # numeric columns come first in the model input)
    monotone: Optional[Dict[str, int]] = None
    # ── data preparation (eu_v8, audit 2026-11-11; reports/eu_v8_prep.md) ──
    # Each defaults to what eu_v4 … eu_v7 did, so their frames still reproduce.
    # which version of the badge rules in src/taxonomy.py (2 = fixed VW / Opel / BMW /
    # Audi / Mercedes rules plus the power check behind them)
    taxonomy_rules: int = 1
    # twin ads of one physical car (same VIN, or identical make / model / version / year /
    # hp / colour / km) share a split, so a dealer's re-post can't sit in train and test
    split_by_car: bool = False
    # src/cleaning.py: wrong asking prices, impossible registrations / mileages / power
    clean_rows: bool = False
    # pre-registered cars out; brand-new list-price ads out and into data/processed/new_prices.csv
    drop_unused_stock: bool = False
    # ── eu_v9 (2026-12-05) ──
    # src/cleaning.py "price under half of similar cars" (same car, year and mileage band, worth EUR 10k+)
    cheap_outliers: bool = False
    # src/price_index.py: older listings' prices brought to the newest market's level with factors
    # measured on matching cars (train rows only); the listed price stays in `price_listed`
    price_index: bool = False
    # ── eu_v10 candidates (2026-12-22) ──
    # src/country_index.py: Dutch, Austrian and French listings brought to German level, per
    # country x fuel x power band (their registration taxes); the listed price stays in `price_listed`
    # (True = all three, or a tuple of the countries to adjust)
    country_index: object = False
    # src/size_features.py: catalog length / width / height / weight and hp per tonne
    size_features: bool = False
    # src/cleaning.py "price over twice similar cars", the other side of cheap_outliers
    pricey_outliers: bool = False
    # src/model_fixes.py: hand-checked listings filed under the wrong model
    # parts of the 2026-12-28 audit to apply: "labels", "generations", "engines", "indexes" (src/label_fixes.py)
    audit_fixes: tuple = ()
    # price ranges calibrated by age as well as support (src/ranges.py)
    range_by_age: bool = False
    model_fixes: bool = False


# EU model — AutoScout24 dataset. Structured columns (no engine/mpg text parsing),
# plus the signals the US data never had: accident history, service history,
# dealer flag, prev owners, and parsed equipment/option counts.
EU_CONFIG = TrainingConfig(
    target="price",

    numeric_features=[
        "year",
        "mileage",
        "car_age",
        "km_per_year",
        "engine_hp",
        "engine_liters",
        "cylinders",
        "co2_emission_grper_km",
        "fuel_cons_comb_l100_km",
        "nr_seats",
        "nr_doors",
        "nr_prev_owners",
        "generation_id",
        # signals the US predictor had to fake:
        "had_accident",
        "has_full_service_history",
        "seller_is_dealer",
        "non_smoking",
        # equipment / options:
        "comfort_count",
        "safety_count",
        "entertainment_count",
        "extra_count",
        "total_options",
    ],

    categorical_features=[
        "manufacturer",
        "model_family",
        "model_gen",
        "transmission",
        "drivetrain",
        "fuel_type",
        "body_type",
        "exterior_color",
        "interior_color",
        "country_code",
    ],

    test_size=0.2,
    random_state=42,
    model_type="xgboost",
    model_params={
        "n_estimators": 600,
        "max_depth": 8,
        "learning_rate": 0.05,
        "subsample": 0.9,
        "colsample_bytree": 0.9,
        "reg_lambda": 1.5,
        "n_jobs": -1,
        "tree_method": "hist",
        "device": DEVICE,
    },

    version_tag="eu_v1",
)

# What the web form can actually provide. Must mirror `_build_row` in
# CARValAPI/app/services/predictor.py: every other EU_CONFIG feature is sent
# as NaN at request time. Used by the as-served evaluation.
FORM_REQUIRED_FEATURES = [
    "year", "mileage", "car_age", "km_per_year", "generation_id",
    "manufacturer", "model_family", "model_gen",
]
FORM_OPTIONAL_FEATURES = [
    "engine_hp", "engine_liters",          # parsed from the engine dropdown
    "transmission", "drivetrain", "fuel_type",
    "exterior_color", "interior_color",
]
FORM_FEATURES = FORM_REQUIRED_FEATURES + FORM_OPTIONAL_FEATURES


# eu_v2 — same model, trained only on what the form provides, so the app no
# longer feeds it "typical" filler for the 17 features it never gets at request
# time (baseline as-served test MAE: eu_v1 EUR 8,384 vs form-only EUR 5,869).
EU_V2_CONFIG = replace(
    EU_CONFIG,
    numeric_features=[c for c in EU_CONFIG.numeric_features if c in FORM_FEATURES],
    categorical_features=[c for c in EU_CONFIG.categorical_features if c in FORM_FEATURES],
    version_tag="eu_v2",
)

# eu_v3 — eu_v2 + honest handling of skipped fields: blank = "unknown" (not the
# most frequent value) and training on a copy with optional fields blanked.
# Dropout rate chosen on val by reports/step2_missing_values.md (minimal-form
# val MAE 15,287 -> 9,129; full form +1.9%).
EU_V3_CONFIG = replace(
    EU_V2_CONFIG,
    native_missing=True,
    field_dropout=0.75,
    version_tag="eu_v3",
)

# The car's identity as the planned form gives it (make → model line → variant,
# plus year). Taxonomy (src/taxonomy.py) and generations (src/generations.py)
# follow from it, so they count as known even in the minimal-form scenario.
IDENTITY_FEATURES = [
    "brand_tier", "variant_tier", "segment", "model_line",
    "gen_code", "gen_index", "gen_start", "design_age", "facelift",
    "listing_year",       # not identity, but always known: the API prices in the newest market
]
# the car's size comes from its identity (eu_v10); power per tonne comes and goes with the engine
IDENTITY_FEATURES += ["length_mm", "width_mm", "height_mm", "curb_weight_kg"]
FORM_OPTIONAL_FEATURES += ["hp_per_ton", "shape"]   # shape: saloon / estate / coupe ... (tested for eu_v10)
FORM_REQUIRED_FEATURES += IDENTITY_FEATURES
FORM_FEATURES = FORM_REQUIRED_FEATURES + FORM_OPTIONAL_FEATURES

# eu_v4 — eu_v3 + what the car IS: brand tier, segment, model line, variant
# tier (taxonomy), and real generations instead of the old lookup's numbering.
# Needs the form's variant step before it can go live.
EU_V4_CONFIG = replace(
    EU_V3_CONFIG,
    numeric_features=[c for c in EU_V3_CONFIG.numeric_features if c != "generation_id"]
                     + ["brand_tier", "variant_tier", "gen_index", "gen_start", "design_age", "facelift"],
    categorical_features=[c for c in EU_V3_CONFIG.categorical_features if c != "model_gen"]
                         + ["segment", "model_line", "gen_code"],
    version_tag="eu_v4",
)

# eu_v5 — eu_v4 as a range model: q10/q25/q50/q75/q90 in one XGBoost model, the
# median is the price, and the 80% / 50% bands are conformally calibrated per
# data-support level (reports/ranges_experiment.md). Median accuracy matched
# eu_v4 in the experiment (val MAE 5,569 vs 5,582).
EU_V5_CONFIG = replace(
    EU_V4_CONFIG,
    quantiles=[0.1, 0.25, 0.5, 0.75, 0.9],
    version_tag="eu_v5",
)

# eu_v6 — eu_v5 trained on two snapshots: AutoScout24 2025 (7 countries) +
# Germany 2023 (reports/dataset_de2023.md). Age is counted at the listing date and
# `listing_year` tells the model which market a price comes from; the API asks
# for the newest market (2025) with the car's age today.
EU_V6_CONFIG = replace(
    EU_V5_CONFIG,
    # 3x more (and more varied) data needs a bigger model: with eu_v5's 600 trees /
    # depth 8 the second dataset cost 6% on the AutoScout24 cars; with 3000 / depth 10
    # it ties the best AutoScout24-only model there and halves the error on the German
    # cars (val, reports/sources_experiment.md)
    model_params={**EU_V5_CONFIG.model_params, "n_estimators": 3000, "max_depth": 10},
    numeric_features=EU_V5_CONFIG.numeric_features + ["listing_year"],
    sources=("as24", "de2023"),
    version_tag="eu_v6",
)

# eu_v7 — eu_v6 + the VW / Skoda / Seat / Opel generations and registration months
# (2026-10-22, reports/vw_generations_experiment.md). A mileage rule
# (monotone={"mileage": -1, "km_per_year": -1}) was tested and left out: with the
# quantile objective XGBoost re-fits leaf values after each tree, which breaks the
# constraint (388 of 500 val price curves still rose somewhere), and it cost ~2%
# accuracy (reports/monotone_experiment.md).
EU_V7_CONFIG = replace(
    EU_V6_CONFIG,
    version_tag="eu_v7",
)

# eu_v8 — eu_v7 with the data fixes from the audit (reports/audit_eu_v7_2026-11-11.md,
# prepared in reports/eu_v8_prep.md): badge rules that no longer call an "R-Kamera" Golf
# a Golf R, a plausibility filter for the asking price, a split by car instead of by ad,
# pre-registered and brand-new stock out of the used-car data, and the owner's 26
# generation corrections (the model pins the generation table it trained with).
# Same features and model size as eu_v7, so a comparison measures the data alone.
EU_V8_CONFIG = replace(
    EU_V7_CONFIG,
    taxonomy_rules=2,
    split_by_car=True,
    clean_rows=True,
    drop_unused_stock=True,
    version_tag="eu_v8",
)

# eu_v9 (2026-12-05) — eu_v8 plus two data fixes, meant as the last retrain on these datasets:
# listings under half the price of similar cars (same car, year and mileage band) out, and the
# Germany 2023 prices brought to 2025 level with factors measured on matching cars, so every
# training price is a 2025 price (src/price_index.py). Same features and model size as eu_v8.
EU_V9_CONFIG = replace(
    EU_V8_CONFIG,
    cheap_outliers=True,
    price_index=True,
    version_tag="eu_v9",
)
# test variants for the decision (val only): without the price index, and with it but without
# `listing_year`, which says less once both markets' prices are on one level
EU_V9_NOINDEX_CONFIG = replace(EU_V9_CONFIG, price_index=False, version_tag="eu_v9_noindex")
EU_V9_NOYEAR_CONFIG = replace(
    EU_V9_CONFIG,
    numeric_features=[f for f in EU_V9_CONFIG.numeric_features if f != "listing_year"],
    version_tag="eu_v9_noyear",
)

# eu_v10 (prepared 2026-12-23, NOT trained yet): meant as the final model. eu_v9 without
# `listing_year` (it gave brands with few 2025 listings a false discount), plus the car's size,
# NL / AT / FR prices on German level, and listings over twice similar cars out.
EU_V10_CONFIG = replace(
    EU_V9_NOYEAR_CONFIG,
    numeric_features=EU_V9_NOYEAR_CONFIG.numeric_features
                     + ["length_mm", "width_mm", "height_mm", "curb_weight_kg", "hp_per_ton"],
    categorical_features=EU_V9_NOYEAR_CONFIG.categorical_features + ["shape"],
    size_features=True,
    taxonomy_rules=3,          # 2 + the A1 quattro, the S e-tron GT and the Mercedes CL (was a CLA)
    country_index=True,
    pricey_outliers=True,
    model_fixes=True,
    range_by_age=True,
    audit_fixes=("labels", "generations", "engines", "indexes"),
    # slower learning, more trees, half the columns per tree, 2025 German ads counted double:
    # val MAE -0.8% overall, -2.5% on 2025 German cars (2 seeds, 2026-12-28; ~55 settings runs)
    model_params={**EU_V9_NOYEAR_CONFIG.model_params, "n_estimators": 5000, "learning_rate": 0.03,
                  "colsample_bytree": 0.5},
    german_2025_weight=2.0,
    version_tag="eu_v10",
)

CONFIGS = {
    "eu_v1": EU_CONFIG,
    "eu_v2": EU_V2_CONFIG,
    "eu_v3": EU_V3_CONFIG,
    "eu_v4": EU_V4_CONFIG,
    "eu_v5": EU_V5_CONFIG,
    "eu_v6": EU_V6_CONFIG,
    "eu_v7": EU_V7_CONFIG,
    "eu_v8": EU_V8_CONFIG,
    "eu_v9": EU_V9_CONFIG,
    "eu_v9_noindex": EU_V9_NOINDEX_CONFIG,
    "eu_v9_noyear": EU_V9_NOYEAR_CONFIG,
    "eu_v10": EU_V10_CONFIG,
}
