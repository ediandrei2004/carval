import json
import re
from pathlib import Path

import pandas as pd


_LOOKUP_PATH = Path(__file__).resolve().parents[1] / "data" / "processed" / "generation_lookup.json"
_lookup_cache: dict | None = None


def _load_lookup() -> dict:
    global _lookup_cache
    if _lookup_cache is None:
        if _LOOKUP_PATH.exists():
            _lookup_cache = json.loads(_LOOKUP_PATH.read_text(encoding="utf-8"))
        else:
            _lookup_cache = {}
    return _lookup_cache


def extract_model_family(make: str, model: str) -> str:
    make = str(make).strip().lower()
    model = str(model).strip()

    if not model or model.lower() in {"nan", "none"}:
        return "Unknown"

    if make == "audi":
        tokens = model.split()
        first = tokens[0]
        # "RS 5" / "RS 7" → "RS5" / "RS7"
        if first == "RS" and len(tokens) > 1 and tokens[1].isdigit():
            return f"RS{tokens[1]}"
        # "e-tron" variants → "e-tron"
        if first.lower() in {"e-tron"}:
            return "e-tron"
        return first

    if make == "bmw":
        first = model.split()[0]
        if first in {"X1", "X2", "X3", "X4", "X5", "X6", "X7",
                     "Z4", "i3", "i4", "i5", "i7", "i8", "iX", "XM",
                     "M2", "M3", "M4", "M5", "M6", "M8"}:
            return first
        # "330 i" / "528 i" → digit series
        m = re.match(r"^(\d)", first)
        if m:
            return f"{m.group(1)} Series"
        # "M340", "M550", "M850" → series from second digit
        m = re.match(r"^M(\d)\d{2}$", first)
        if m:
            return f"{m.group(1)} Series"
        return first

    if make in {"mercedes-benz", "mercedes benz", "mercedes"}:
        tokens = model.split()
        first = tokens[0]

        # "SL-Class SL 550" → strip -Class suffix → "SL"
        if first.endswith("-Class"):
            return first  # keep as-is so lookup keys match

        # "AMG G 63 Base" → second token is the real model family
        if first == "AMG" and len(tokens) > 1:
            second = tokens[1]
            if second in {"G", "GT", "GLE", "GLC", "GLS", "GLA", "GLB", "C", "E", "S", "CLA", "CLS", "SL"}:
                if second == "G":
                    return "G-Class"
                if second in {"C", "E", "S"}:
                    return f"{second}-Class"
                return second
            return f"AMG {second}"

        if re.match(r"^[ABCES]\d+", first):
            return f"{first[0]}-Class"
        if first in {"CLA", "CLS", "GLA", "GLB", "GLC", "GLE", "GLS",
                     "GLK", "GL", "SL", "SLC", "SLK", "G", "Sprinter", "Metris"}:
            if first == "G":
                return "G-Class"
            if first == "GL":
                return "GL-Class"
            if first == "GLK":
                return "GLK-Class"
            return first
        if first in {"A", "B", "C", "E", "S", "M"}:
            return f"{first}-Class"
        if first == "M-Class":
            return "M-Class"
        return first

    return model.split()[0]


def _lookup_generation(manufacturer: str, model_family: str, year: int) -> tuple[int, str]:
    """Return (gen_id, gen_label) from the ground-truth lookup, or (-1, 'unknown')."""
    lookup = _load_lookup()
    brand_map = lookup.get(manufacturer) or lookup.get(
        next((k for k in lookup if k.lower() == manufacturer.lower()), ""), {}
    )
    ranges = brand_map.get(model_family)
    if not ranges:
        return -1, "unknown"
    for start, end, gen_id in ranges:
        if start <= year <= end:
            return gen_id, f"gen_{gen_id}"
    return -1, "unknown"


def apply_generation_lookup(df: pd.DataFrame) -> pd.DataFrame:
    """
    Primary path: assigns generation_id/generation_label from the ground-truth lookup.
    Rows whose make/model_family aren't in the lookup get generation_id = -1.
    Expects columns: manufacturer, model, year.
    Adds columns: model_family, generation_id, generation_label.
    """
    out = df.copy()

    if "model_family" not in out.columns:
        out["model_family"] = out.apply(
            lambda r: extract_model_family(r["manufacturer"], r["model"]), axis=1
        )

    results = out.apply(
        lambda r: _lookup_generation(r["manufacturer"], r["model_family"], int(r["year"]))
        if pd.notna(r.get("year")) else (-1, "unknown"),
        axis=1,
    )

    out["generation_id"] = results.map(lambda x: x[0]).astype(int)
    out["generation_label"] = results.map(lambda x: x[1])
    return out


def detect_generations_from_prices(
    df,
    manufacturer_col="manufacturer",
    model_col="model_family",
    year_col="year",
    price_col="price",
    min_year_samples=8,
    min_model_years=3,
    jump_threshold=0.30,
):
    """
    Fallback price-based generation detection for models not covered by the lookup.
    Groups by manufacturer + model_family + year, finds large upward price jumps.
    """
    work = df.copy()

    required_cols = [manufacturer_col, model_col, year_col, price_col]
    missing = [c for c in required_cols if c not in work.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    work = work.dropna(subset=required_cols).copy()
    work[year_col] = pd.to_numeric(work[year_col], errors="coerce")
    work[price_col] = pd.to_numeric(work[price_col], errors="coerce")
    work = work.dropna(subset=[year_col, price_col])
    work = work[(work[price_col] > 0)]
    work = work[(work[year_col] >= 1980) & (work[year_col] <= pd.Timestamp.now().year + 1)]

    yearly = (
        work.groupby([manufacturer_col, model_col, year_col])
        .agg(
            yearly_median_price=(price_col, "median"),
            yearly_count=(price_col, "size"),
        )
        .reset_index()
    )

    yearly = yearly[yearly["yearly_count"] >= min_year_samples].copy()

    if yearly.empty:
        out = df.copy()
        out["generation_id"] = -1
        out["generation_label"] = "unknown"
        return out, yearly

    valid_models = (
        yearly.groupby([manufacturer_col, model_col])[year_col]
        .nunique()
        .reset_index(name="valid_years")
    )
    valid_models = valid_models[valid_models["valid_years"] >= min_model_years]

    yearly = yearly.merge(
        valid_models[[manufacturer_col, model_col]],
        on=[manufacturer_col, model_col],
        how="inner",
    )

    if yearly.empty:
        out = df.copy()
        out["generation_id"] = -1
        out["generation_label"] = "unknown"
        return out, yearly

    yearly = yearly.sort_values([manufacturer_col, model_col, year_col]).copy()

    yearly["smoothed_price"] = (
        yearly.groupby([manufacturer_col, model_col])["yearly_median_price"]
        .transform(lambda s: s.rolling(window=3, center=True, min_periods=1).mean())
    )

    yearly["prev_price"] = yearly.groupby([manufacturer_col, model_col])["smoothed_price"].shift(1)
    yearly["next_price"] = yearly.groupby([manufacturer_col, model_col])["smoothed_price"].shift(-1)
    yearly["price_jump_pct"] = yearly["yearly_median_price"] / yearly["prev_price"] - 1

    yearly["gen_break"] = (
        (yearly["price_jump_pct"] >= jump_threshold)
        & (
            yearly["next_price"].isna()
            | (yearly["next_price"] >= yearly["smoothed_price"] * 0.90)
        )
    )

    first_rows = yearly.groupby([manufacturer_col, model_col]).head(1).index
    yearly.loc[first_rows, "gen_break"] = False

    yearly["generation_id"] = (
        yearly.groupby([manufacturer_col, model_col])["gen_break"]
        .cumsum()
        .astype(int)
    )
    yearly["generation_label"] = "gen_" + yearly["generation_id"].astype(str)

    df_out = df.merge(
        yearly[[manufacturer_col, model_col, year_col, "generation_id", "generation_label"]],
        on=[manufacturer_col, model_col, year_col],
        how="left",
    )

    df_out["generation_id"] = df_out["generation_id"].fillna(-1).astype(int)
    df_out["generation_label"] = df_out["generation_label"].fillna("unknown")

    return df_out, yearly
