# src/config.py

from dataclasses import dataclass, replace
from typing import List, Dict, Optional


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

CONFIGS = {
    "eu_v1": EU_CONFIG,
    "eu_v2": EU_V2_CONFIG,
}
