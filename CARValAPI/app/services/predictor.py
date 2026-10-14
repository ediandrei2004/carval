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

import json

from src.config import CONFIGS
from src.generation_detection import extract_model_family, _lookup_generation
from src.generations import assign_generations, load_generations
from src.taxonomy import VARIANT_NAMES, line_and_variant, load_brand_tiers, load_model_lines

# Which trained model the API serves. Older versions (eu_v1 … eu_v3) are kept on
# disk; switch back by changing this name.
ACTIVE_CONFIG = "eu_v4"
_CFG = CONFIGS[ACTIVE_CONFIG]

_MODEL_PATH = _ML_DIR / "models" / f"model_{_CFG.version_tag}.pkl"
model = joblib.load(_MODEL_PATH)

# _build_row produces every EU column; the model only receives its own features.
_FEATURE_COLS = _CFG.numeric_features + _CFG.categorical_features

# what the car IS (eu_v4): reference tables loaded once
_BRAND_TIER = load_brand_tiers().set_index("brand")["tier"].to_dict()
_SEGMENT = {(b, l): s for b, l, s in load_model_lines()[["brand", "model_line", "segment"]].itertuples(index=False)}
_GENERATIONS = load_generations()
# (make, line, variant tier) → the old-style model_family eu_v4 still uses as a feature
_FAMILY_MAP = json.loads((_ML_DIR / "data" / "processed" / "line_variant_family.json").read_text(encoding="utf-8"))


def _identity(car_data) -> tuple[str, int, str]:
    """(model_line, variant_tier, model_family). The new form sends a model line +
    variant; the old form sent a model family ('RS5'), which the rules still map."""
    make, variant = car_data.manufacturer, getattr(car_data, "variant", None) or ""
    line, rule_tier = line_and_variant(make, car_data.model, variant)
    tier = car_data.variant_tier if getattr(car_data, "variant_tier", None) is not None else rule_tier
    family = _FAMILY_MAP.get(f"{make}|{line}|{tier}") or extract_model_family(make, car_data.model)
    return line, int(tier), family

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

    model_line, variant_tier, model_family = _identity(car_data)
    generation_id, _ = _lookup_generation(car_data.manufacturer, model_family, car_data.year)
    gen = assign_generations(pd.DataFrame([{
        "manufacturer": car_data.manufacturer, "model_line": model_line,
        "year": car_data.year, "fuel_type": car_data.fuel_type or "",
    }]), _GENERATIONS).iloc[0]

    engine_text = car_data.engine or ""

    return {
        # what the car is (eu_v4)
        "brand_tier": _BRAND_TIER.get(car_data.manufacturer, np.nan),
        "variant_tier": variant_tier,
        "segment": _SEGMENT.get((car_data.manufacturer, model_line), "unknown"),
        "model_line": model_line,
        "gen_code": gen["gen_code"],
        "gen_index": gen["gen_index"],
        "gen_start": gen["gen_start"],
        "design_age": gen["design_age"],
        "facelift": gen["facelift"],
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

    engine_hp = row["engine_hp"]
    engine_liters = row["engine_liters"]

    explanations = []

    if row["gen_code"] != "unknown":
        stage = "after its facelift" if row["facelift"] == 1 else "before its facelift"
        explanations.append(
            f"Identified as the {car_data.manufacturer} {row['gen_code']} generation ({stage}), "
            f"so the price reflects that generation, not just the model year."
        )
    else:
        explanations.append("Price based on make, model, year, and mileage.")

    if row["variant_tier"] > 0:
        name = getattr(car_data, "variant", None) or row["model_line"]
        explanations.append(
            f"{name} priced as a {VARIANT_NAMES[row['variant_tier']]} version of the {row['model_line']}."
        )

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
    base = _build_row(car_data)                    # identity and generation computed once
    safe_age = base["car_age"] if base["car_age"] > 0 else 1
    rows = [{**base, "mileage": m, "km_per_year": m / safe_age} for m in mileages]
    df = pd.DataFrame(rows)[_FEATURE_COLS]
    prices = model.predict(df)
    return {
        "points": [
            {"mileage": m, "price": round(float(p), 2)}
            for m, p in zip(mileages, prices)
        ]
    }
