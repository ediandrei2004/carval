"""
Adapter for the "Germany Used Cars Dataset 2023" (Kaggle, wspirat; CC0 public
domain): 251k AutoScout24 Germany listings scraped in 2023.

It turns the file into the same columns `load_eu_data` produces, so both
sources can be stacked. What the file lacks is left unknown (NaN / "unknown"),
the same way the API leaves blank form fields. The engine size, which the file
doesn't have, comes from the car catalog when the power, fuel and year point to
exactly one displacement (src/catalog_link.py).

Every row is tagged `source="de2023"`, `listing_year=2023`.
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd

from .data_loading_eu import UNKNOWN, UNKNOWN_FILL_COLS, _MISSING_TOKENS
from .generation_detection import apply_generation_lookup

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
REF_DIR = DATA_DIR / "reference"
LISTING_YEAR = 2023

FUEL = {
    "Petrol": "Gasoline", "Diesel": "Diesel", "Hybrid": "Electric/Gasoline",
    "Diesel Hybrid": "Electric/Diesel", "Electric": "Electric", "LPG": "LPG",
    "CNG": "CNG", "Ethanol": "Ethanol", "Hydrogen": "Others", "Other": "Others",
}
# all-wheel drive is named in the free-text description; its absence says nothing
_AWD = re.compile(r"\b(?:quattro|xdrive|4matic|4motion|allrad|4x4|awd|4wd|all4|q4)\b", re.I)


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _make_names() -> dict:
    """'mercedes-benz' → 'Mercedes-Benz', from our brand list."""
    brands = pd.read_csv(REF_DIR / "brand_tiers.csv")["brand"]
    return {_slug(b): b for b in brands}


def _strip_brand(model: str, make: str) -> str:
    """'Mercedes-Benz E 220' → 'E 220'; the file prefixes every model with the brand,
    in its own spelling (SEAT, MINI, Land Rover...)."""
    pat = r"^\s*" + r"[\s-]*".join(re.escape(p) for p in re.split(r"[\s-]+", make)) + r"\b\s*"
    return re.sub(pat, "", model, flags=re.I).strip()


def _number(series: pd.Series) -> pd.Series:
    """'10,9 l/100 km' → 10.9; '- (g/km)' → NaN."""
    s = series.astype(str).str.extract(r"(\d+(?:[.,]\d+)?)")[0].str.replace(",", ".")
    return pd.to_numeric(s, errors="coerce")


def load_de2023_data(
    filename: str = "germany_2023/data.csv",
    price_min: float = 500,
    price_max: float = 500_000,
    mileage_max: float = 500_000,
    report: dict | None = None,
) -> pd.DataFrame:
    raw = pd.read_csv(DATA_DIR / "raw" / filename, low_memory=False)
    steps = {"rows in file": len(raw)}

    df = pd.DataFrame({
        "id": "de2023-" + raw["Unnamed: 0"].astype(str),
        "source": "de2023",
        "listing_year": LISTING_YEAR,
        "country_code": "DE",
        "manufacturer": raw["brand"].map(_make_names()),
        "model_raw": raw["model"].astype(str),
        "model_version": raw["offer_description"],
        "year": pd.to_numeric(raw["year"], errors="coerce"),
        # "MM/YYYY": the month tells generations apart in a changeover year
        "reg_month": pd.to_datetime(raw["registration_date"], format="%m/%Y", errors="coerce").dt.month,
        "price": pd.to_numeric(raw["price_in_euro"], errors="coerce"),
        "mileage": pd.to_numeric(raw["mileage_in_km"], errors="coerce"),
        "engine_hp": pd.to_numeric(raw["power_ps"], errors="coerce"),
        "engine_kw": pd.to_numeric(raw["power_kw"], errors="coerce"),
        "transmission": raw["transmission_type"].replace("Unknown", UNKNOWN),
        "fuel_type": raw["fuel_type"].map(FUEL).fillna(UNKNOWN),
        "exterior_color": raw["color"].astype(str).str.title(),
        "fuel_cons_comb_l100_km": _number(raw["fuel_consumption_l_100km"]),
        "co2_emission_grper_km": _number(raw["fuel_consumption_g_km"]),
    })
    # ~200 rows are shifted one column over (the price lands in `year` etc.);
    # they fail the numeric parses and the make lookup
    df = df.dropna(subset=["manufacturer", "year", "price", "mileage"])
    steps["after dropping broken rows"] = len(df)

    df["model"] = [_strip_brand(m, b) for m, b in zip(df["model_raw"], df["manufacturer"])]
    df = df[df["model"].str.len() > 0]          # brand only, no model
    steps["after dropping rows without a model"] = len(df)

    awd = df["model_version"].astype(str).str.contains(_AWD)
    df["drivetrain"] = np.where(awd, "4WD", UNKNOWN)
    for col in ["body_type", "interior_color"]:
        df[col] = UNKNOWN
    for col in UNKNOWN_FILL_COLS:
        df[col] = df[col].replace(_MISSING_TOKENS, UNKNOWN)

    # same filters as the AutoScout24 loader
    df = df[(df["price"] > price_min) & (df["price"] < price_max)]
    df = df[(df["mileage"] >= 0) & (df["mileage"] < mileage_max)]
    df = df[(df["year"] >= 1980) & (df["year"] <= LISTING_YEAR + 1)]
    steps["after price/mileage/year filters"] = len(df)
    df = df.drop_duplicates(subset=["manufacturer", "model", "year", "mileage", "price", "engine_hp"])
    steps["after removing duplicates"] = len(df)

    df["year"] = df["year"].astype(int)
    df = apply_generation_lookup(df)
    df["model_gen"] = df["model_family"] + "_gen" + df["generation_id"].astype(str)
    df["engine_liters"] = np.nan                # filled from the catalog in load_de2023_enriched

    # age at the time of listing (not today): a 2019 car listed in 2023 was 4
    df["car_age"] = (df["listing_year"] - df["year"]).clip(lower=0)
    df["km_per_year"] = df["mileage"] / df["car_age"].replace(0, 1)

    if report is not None:
        report.update(steps)
    return df.drop(columns=["model_raw"]).reset_index(drop=True)


def load_de2023_enriched(rules: int = 1, **kwargs) -> pd.DataFrame:
    """Adapter + taxonomy (`rules` = badge-rule version, src/taxonomy.py) + generations +
    catalog link (engine size where unambiguous)."""
    from .catalog_link import link_listings, resolve_lines
    from .generations import assign_generations
    from .taxonomy import apply_taxonomy
    df = resolve_lines(apply_taxonomy(load_de2023_data(**kwargs), rules=rules))
    df = link_listings(assign_generations(df))
    df["engine_liters"] = df["cat_liters"]
    return df
