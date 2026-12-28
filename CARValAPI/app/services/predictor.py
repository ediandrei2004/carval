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

from src import mileage_curve as MC
from src import ranges as R
from src.config import CONFIGS
from src.generation_detection import extract_model_family, _lookup_generation
from src.generations import assign_generations, load_generations, pinned_path
from src.catalog_link import LineResolver
from src.size_features import add_size, size_table
from src.taxonomy import VARIANT_NAMES, line_and_variant, load_brand_tiers, segment_lookup, segment_of

# Which trained model the API serves. Older versions (eu_v1 … eu_v4) are kept on
# disk; switch back by changing this name.
ACTIVE_CONFIG = "eu_v9"  # live since 2026-12-05 (2023 prices indexed to 2025, cheap outliers dropped; reports/compare_eu_v8_eu_v9.md)
_CFG = CONFIGS[ACTIVE_CONFIG]

_MODEL_PATH = _ML_DIR / "models" / f"model_{_CFG.version_tag}.pkl"
model = joblib.load(_MODEL_PATH)
# trained on the GPU, served on the CPU: a web server shouldn't need a graphics card
_xgb = model.regressor_.named_steps["regressor"] if hasattr(model, "regressor_") else model.named_steps["regressor"]
_xgb.set_params(device="cpu")
_xgb.get_booster().set_param({"device": "cpu"})

# price ranges (range models only): conformal calibration + training support table
_RANGES = None
if _CFG.quantiles:
    _RANGES = json.loads((_ML_DIR / "models" / f"model_{_CFG.version_tag}.ranges.json").read_text(encoding="utf-8"))
    _SUPPORT = _RANGES["support_table"]
    _KNOWN_BRANDS, _KNOWN_LINES = R.known_sets(_SUPPORT)
    _CALIB = _RANGES["calibration"]

# multi-source models (eu_v6+) learned prices from several years' markets: they price in the newest one
# (`listing_year`), and the car's age is counted in that same year, as in training (car_age = listing year -
# registration year). Counting age from today (2026) with a 2025 market gave a combination the model never saw,
# about -2.4% off in no consistent way (audit, 2026-11-11). So prices are "at 2025 market prices", and the form
# offers registrations up to that year only (user decision: newer models have no price data anyway).
_MARKET_YEAR = (_RANGES or {}).get("market_year")
_N_LISTINGS = (_RANGES or {}).get("n_rows") or 107_951

# SHAP explanations (TreeSHAP on the price output, grouped into readable factors)
from src.explain import Explainer
_EXPLAINER = Explainer(model, _CFG)

# _build_row produces every EU column; the model only receives its own features.
_FEATURE_COLS = _CFG.numeric_features + _CFG.categorical_features

# what the car IS (eu_v4): reference tables loaded once
_BRAND_TIER = load_brand_tiers().set_index("brand")["tier"].to_dict()
_SEGMENT = segment_lookup()
# eu_v6+ were trained on catalog spellings of the model lines ("Model S", "Hatch", "Tucson")
_RESOLVE = LineResolver() if _CFG.sources else None
# eu_v10+: length, width, height and weight per line, version tier and year, from the catalog
_SIZE = size_table() if _CFG.size_features else None
# the generation table this model was trained with (falls back to the live one for old models)
_GENERATIONS = load_generations(pinned_path(_CFG.version_tag))
# (make, line, variant tier) → the old-style model_family eu_v4 still uses as a feature
_FAMILY_MAP = json.loads((_ML_DIR / "data" / "processed" / "line_variant_family.json").read_text(encoding="utf-8"))


def _identity(car_data) -> tuple[str, int, str]:
    """(model_line, variant_tier, model_family). The new form sends a model line +
    variant; the old form sent a model family ('RS5'), which the rules still map."""
    make, variant = car_data.manufacturer, getattr(car_data, "variant", None) or ""
    # the badge rules the served model was trained with (eu_v8: rules 2, no more "R-Kamera" Golf Rs)
    line, rule_tier = line_and_variant(make, car_data.model, variant, rules=_CFG.taxonomy_rules)
    if _RESOLVE is not None:
        line = _RESOLVE(make, line, car_data.model)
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
    price_year = _MARKET_YEAR if _MARKET_YEAR is not None else datetime.now().year
    km = car_data.mileage if mileage is None else mileage
    car_age = max(price_year - car_data.year, 0)
    safe_age = car_age if car_age > 0 else 1

    model_line, variant_tier, model_family = _identity(car_data)
    generation_id, _ = _lookup_generation(car_data.manufacturer, model_family, car_data.year)
    gen = assign_generations(pd.DataFrame([{
        "manufacturer": car_data.manufacturer, "model_line": model_line,
        "year": car_data.year, "fuel_type": car_data.fuel_type or "",
        "gen_choice": getattr(car_data, "generation", None) or None,
    }]), _GENERATIONS).iloc[0]

    engine_text = car_data.engine or ""

    row = {
        # what the car is (eu_v4)
        "brand_tier": _BRAND_TIER.get(car_data.manufacturer, np.nan),
        "variant_tier": variant_tier,
        "segment": segment_of(_SEGMENT, car_data.manufacturer, model_line),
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
        "listing_year": _MARKET_YEAR if _MARKET_YEAR is not None else np.nan,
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
        "shape": getattr(car_data, "shape", None) or "unknown",     # eu_v10+
    }
    if _CFG.size_features:
        row = add_size(pd.DataFrame([row]), _SIZE).iloc[0].to_dict()
    return row


_SHAPE_NAMES = {"saloon": "saloon", "estate": "estate", "coupe": "coupé", "sportback": "Sportback / Gran Coupé",
                "cabrio": "convertible", "hatch": "hatchback", "suv": "regular SUV", "van": "van"}
_SUPPORT_NOTES = {
    "200+": "Many comparable cars in our data, so this range is tight.",
    "50-199": "Plenty of comparable cars in our data.",
    "10-49": "A fair number of comparable cars in our data.",
    "1-9": "Only a few comparable cars in our data, so the range is wider.",
    "0": "We have this model, but not this version in these years, so the range is wide.",
    "unseen line": "We have no listings of this model; the estimate comes from similar cars and the range is wide.",
    "unseen brand": "We have no listings of this brand; the estimate comes from similar cars and the range is wide.",
}


def _calibrated(rows: list[dict], car_data) -> tuple[np.ndarray, str, int]:
    """Calibrated quantiles [q10, q25, q50, q75, q90] per row + the car's support."""
    df = pd.DataFrame(rows)[_FEATURE_COLS]
    raw = np.asarray(model.predict(df))
    if _RANGES is None:                            # single-value model: a ±7% placeholder band
        p = raw.reshape(-1)
        return np.column_stack([p * 0.93, p * 0.965, p, p * 1.035, p * 1.07]), "unknown", 0
    q = R.sort_quantiles(raw)
    r = rows[0]
    bucket = R.support_bucket(_SUPPORT, _KNOWN_BRANDS, _KNOWN_LINES,
                              car_data.manufacturer, r["model_line"], r["variant_tier"], car_data.year)
    n = R.support_count(_SUPPORT, car_data.manufacturer, r["model_line"], r["variant_tier"], car_data.year)
    scen = "minimal form" if np.isnan(r["engine_hp"]) else "full form"
    cal = R.widen(q, *(R.widening(_CALIB, band, scen, bucket, r["car_age"]) for band in ("80", "50")))
    return cal, bucket, n


def _mileage_profile(base: dict, car_data) -> tuple[np.ndarray, np.ndarray, str, int]:
    """The car's calibrated quantiles over the mileage grid plus its own mileage, smoothed so the
    price never rises with more km (src/mileage_curve.py): (km points, quantiles, bucket, support).
    /predict and /predict/curve both read from this curve, anchored at the car's own mileage, so
    the single price and the depreciation graph agree there."""
    own = car_data.mileage
    safe_age = base["car_age"] if base["car_age"] > 0 else 1
    km = MC.points(own)
    rows = [{**base, "mileage": float(m), "km_per_year": m / safe_age} for m in km]
    cal, bucket, n = _calibrated(rows, car_data)
    return km, MC.smooth(km, cal, own), bucket, n


def _driver_detail(factor: str, row: dict, car_data) -> str:
    """What the factor is for this car, in words."""
    blank = "not specified"
    def has(v):
        return v is not None and not (isinstance(v, float) and np.isnan(v)) and v != ""
    if factor == "Model":
        return f"{car_data.manufacturer} {row['model_line']}"
    if factor == "Version":
        v = getattr(car_data, "variant", None)
        return v if v and v != row["model_line"] else f"standard {row['model_line']}"
    if factor == "Shape":
        s = getattr(car_data, "shape", None)
        return _SHAPE_NAMES.get(s, s) if has(s) else blank
    if factor == "Generation":
        if row["gen_code"] == "unknown":
            return "generation not known"
        return f"{row['gen_code']}" + (", facelift" if row["facelift"] == 1 else "")
    if factor == "Age":
        return f"first registered {car_data.year}"
    if factor == "Mileage":
        return f"{int(row['mileage']):,} km"
    if factor == "Engine":
        return car_data.engine if has(car_data.engine) else blank
    if factor == "Gearbox":
        return car_data.transmission if has(car_data.transmission) else blank
    if factor == "Drivetrain":
        return car_data.drivetrain if has(car_data.drivetrain) else blank
    if factor == "Fuel":
        return car_data.fuel_type if has(car_data.fuel_type) else blank
    if factor == "Market":
        return f"asking prices of the {_MARKET_YEAR} market"
    if factor == "Colours":
        parts = [p for p in [car_data.exterior_color, car_data.interior_color] if has(p)]
        return " / ".join(parts) if parts else blank
    return ""


def predict_car_price(car_data):
    row = _build_row(car_data)
    km, profile, bucket, n_support = _mileage_profile(row, car_data)
    cal = MC.at(km, profile, row["mileage"])
    q10, q25, q50, q75, q90 = (float(x) for x in cal[0])
    predicted_price, low, high = q50, q10, q90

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
    elif not np.isnan(engine_hp):              # electric cars, and a power the owner typed in
        explanations.append(f"{int(engine_hp)} hp factored into the estimate.")
    elif not np.isnan(engine_liters):
        explanations.append(f"{engine_liters}L engine displacement factored in.")
    else:
        explanations.append("Add engine details for a more precise estimate.")

    if car_data.transmission:
        explanations.append(f"{car_data.transmission} transmission accounted for.")

    explanations.append(
        f"Estimate in EUR, grounded in {_N_LISTINGS:,} European market listings."
    )

    shap = _EXPLAINER.explain_row(pd.DataFrame([row])[_FEATURE_COLS])
    if row["gen_code"] == "unknown":
        # "generation unknown" mostly marks brands without curated generations (cheaper non-German
        # cars), i.e. a model effect: show it under Model, not as a penalty for missing info
        by = {d["factor"]: d for d in shap["drivers"]}
        if "Generation" in by and "Model" in by:
            g, m = by.pop("Generation"), by["Model"]
            m["eur"] += g["eur"]
            m["log"] += g["log"]
            m["pct"] = float(np.expm1(m["log"]) * 100)
            shap["drivers"] = sorted(by.values(), key=lambda d: -abs(d["eur"]))
    # the mileage smoothing moved the price a little away from the raw model output: that
    # difference is a mileage effect, so it goes to the Mileage driver and the sum stays exact
    by = {d["factor"]: d for d in shap["drivers"]}
    if "Mileage" in by and shap["price"] > 0:
        m = by["Mileage"]
        m["eur"] += q50 - shap["price"]
        m["log"] += float(np.log(q50 / shap["price"]))
        m["pct"] = float(np.expm1(m["log"]) * 100)
        shap["drivers"] = sorted(by.values(), key=lambda d: -abs(d["eur"]))
    drivers = [{"factor": d["factor"], "detail": _driver_detail(d["factor"], row, car_data),
                "effect_eur": round(d["eur"], 0), "effect_pct": round(d["pct"], 1)}
               for d in shap["drivers"]]

    result = {
        "predicted_price": round(predicted_price, 2),
        "baseline_price": round(shap["baseline"], 0),   # the model's price for the average listing
        "drivers": drivers,                              # SHAP: what moved the price from the baseline
        "price_range_low": round(low, 2),          # 80% of comparable cars are listed in this band
        "price_range_high": round(high, 2),
        "typical_low": round(q25, 2),              # the middle half of the market
        "typical_high": round(q75, 2),
        "support": {"comparable_listings": int(n_support), "level": bucket,
                    "note": _SUPPORT_NOTES.get(bucket, "")},
        "explanations": explanations,
        "deal": None,
        "market_year": _MARKET_YEAR,
    }
    asking = getattr(car_data, "asking_price", None)
    if asking:
        result["deal"] = R.deal_verdict(float(asking), cal[0])
    return result


def predict_curve(car_data, mileages: list[int]):
    """
    Price the same car at many mileage points in one model call.
    Powers the what-if slider and depreciation curve in the frontend.
    """
    mileages = [max(0, int(m)) for m in mileages][:200]
    base = _build_row(car_data)                    # identity and generation computed once
    km, profile, _, _ = _mileage_profile(base, car_data)
    cal = MC.at(km, profile, mileages)             # the same smoothed curve /predict reads from
    return {
        "points": [
            {"mileage": m, "price": round(float(q[2]), 2), "low": round(float(q[0]), 2), "high": round(float(q[4]), 2)}
            for m, q in zip(mileages, cal)
        ]
    }
