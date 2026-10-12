import sys
import re
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime

# Allow importing from CARValML
_ML_DIR = Path(__file__).resolve().parents[3] / "CARValML"
if str(_ML_DIR) not in sys.path:
    sys.path.insert(0, str(_ML_DIR))

from src.config import CONFIGS
from src.generation_detection import extract_model_family, _lookup_generation

# Which trained model the API serves. Older versions (eu_v1, eu_v2) are kept on
# disk; switch back by changing this name.
ACTIVE_CONFIG = "eu_v3"
_CFG = CONFIGS[ACTIVE_CONFIG]

_MODEL_PATH = _ML_DIR / "models" / f"model_{_CFG.version_tag}.pkl"
model = joblib.load(_MODEL_PATH)

# _build_row produces every EU column; the model only receives its own features.
_FEATURE_COLS = _CFG.numeric_features + _CFG.categorical_features

_HP_RE = re.compile(r"(\d+)\s*(?:HP|BHP|PS|CV)\b", re.IGNORECASE)
_LITERS_RE = re.compile(r"(\d\.\d)\s*L", re.IGNORECASE)
_LITERS_FALLBACK_RE = re.compile(r"(\d\.\d)\s+[A-Z]")


def _parse_liters(text: str | None) -> float:
    if not text:
        return np.nan
    m = _LITERS_RE.search(text) or _LITERS_FALLBACK_RE.search(text)
    return float(m.group(1)) if m else np.nan


def _parse_hp(text: str | None) -> float:
    if not text:
        return np.nan
    m = _HP_RE.search(text)
    return float(m.group(1)) if m else np.nan


def _build_row(car_data, mileage: int | None = None) -> dict:
    """
    Full EU feature row for one car. Anything the user can't know stays NaN —
    the pipeline's imputers fill numeric gaps with the median and categorical
    gaps with the most frequent value from training.
    """
    current_year = datetime.now().year
    km = car_data.mileage if mileage is None else mileage
    car_age = max(current_year - car_data.year, 0)
    safe_age = car_age if car_age > 0 else 1

    model_family = extract_model_family(car_data.manufacturer, car_data.model)
    generation_id, _ = _lookup_generation(car_data.manufacturer, model_family, car_data.year)

    engine_text = car_data.engine or ""

    return {
        # numeric
        "year": car_data.year,
        "mileage": km,                          # kilometres
        "car_age": car_age,
        "km_per_year": km / safe_age,
        "engine_hp": _parse_hp(engine_text),
        "engine_liters": _parse_liters(engine_text),
        "cylinders": np.nan,
        "co2_emission_grper_km": np.nan,
        "fuel_cons_comb_l100_km": np.nan,
        "nr_seats": np.nan,
        "nr_doors": np.nan,
        "nr_prev_owners": np.nan,
        "generation_id": generation_id,
        "had_accident": np.nan,
        "has_full_service_history": np.nan,
        "seller_is_dealer": np.nan,
        "non_smoking": np.nan,
        "comfort_count": np.nan,
        "safety_count": np.nan,
        "entertainment_count": np.nan,
        "extra_count": np.nan,
        "total_options": np.nan,
        # categorical
        "manufacturer": car_data.manufacturer,
        "model_family": model_family,
        "model_gen": f"{model_family}_gen{generation_id}",
        "transmission": car_data.transmission or np.nan,
        "drivetrain": car_data.drivetrain or np.nan,
        "fuel_type": car_data.fuel_type or np.nan,
        "body_type": np.nan,
        "exterior_color": car_data.exterior_color or np.nan,
        "interior_color": car_data.interior_color or np.nan,
        "country_code": np.nan,
    }


def predict_car_price(car_data):
    row = _build_row(car_data)
    df = pd.DataFrame([row])[_FEATURE_COLS]
    predicted_price = float(model.predict(df)[0])

    low = predicted_price * 0.93
    high = predicted_price * 1.07

    generation_id = row["generation_id"]
    model_family = row["model_family"]
    engine_hp = row["engine_hp"]
    engine_liters = row["engine_liters"]

    explanations = []

    if generation_id >= 0:
        explanations.append(
            f"Vehicle generation identified — pricing reflects the gen {generation_id + 1} "
            f"{model_family}, not just the model year."
        )
    else:
        explanations.append("Price based on make, model, year, and mileage.")

    if not np.isnan(engine_hp) and not np.isnan(engine_liters):
        explanations.append(
            f"{engine_liters}L engine with {int(engine_hp)} hp factored into the estimate."
        )
    elif not np.isnan(engine_liters):
        explanations.append(f"{engine_liters}L engine displacement factored in.")
    else:
        explanations.append("Add engine details for a more precise estimate.")

    if car_data.transmission:
        explanations.append(f"{car_data.transmission} transmission accounted for.")

    explanations.append(
        "Estimate in EUR, grounded in 107,951 European market listings."
    )

    return {
        "predicted_price": round(predicted_price, 2),
        "price_range_low": round(low, 2),
        "price_range_high": round(high, 2),
        "confidence": 0.82,
        "explanations": explanations,
    }


def predict_curve(car_data, mileages: list[int]):
    """
    Price the same car at many mileage points in one model call.
    Powers the what-if slider and depreciation curve in the frontend.
    """
    mileages = [max(0, int(m)) for m in mileages][:200]
    rows = [_build_row(car_data, mileage=m) for m in mileages]
    df = pd.DataFrame(rows)[_FEATURE_COLS]
    prices = model.predict(df)
    return {
        "points": [
            {"mileage": m, "price": round(float(p), 2)}
            for m, p in zip(mileages, prices)
        ]
    }
