"""Bring older listings' asking prices to the newest market's level (eu_v9, 2026-12-05).

The Germany 2023 listings were asked two years before the AutoScout24 2025 snapshot. For most
cars that barely matters (same car, same age and mileage: 2025 vs 2023 about -2% overall), but
some groups moved a lot: electric cars about -15%, plug-in hybrids about -5%, nearly new cars
about -6% (bigger new-car discounts). The user wants every training price to be a 2025 price,
so the thesis never shows 2023 prices.

How the factors are measured:
- cells of the same car listed in both markets: make, model line, version level, age at listing,
  fuel and a 25k km band, with at least MIN_PER_SIDE listings on each side
- train rows only, so validation and test prices never shape the factor
- the log price ratio per cell, averaged per (fuel group x age band) with each cell weighted by
  its listings, and shrunk towards the overall shift (SHRINK listings' worth), so a thin group
  can't get a wild factor
Each older listing's price is multiplied by its group's factor; the listed price stays in
`price_listed`. The factors are written next to the dropped-rows log for the thesis.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

MIN_PER_SIDE = 3
SHRINK = 200
SHRINK_POWER = 60      # with matched_power: weights are the smaller evidence, so the pull is smaller too
FUEL_GROUP = {"Gasoline": "petrol", "LPG": "petrol", "CNG": "petrol", "Ethanol": "petrol", "Others": "petrol",
              "Diesel": "diesel", "Electric/Gasoline": "plug-in hybrid", "Electric/Diesel": "plug-in hybrid",
              "Electric": "electric"}
AGE_BANDS = [(0, 1), (2, 4), (5, 8), (9, 14), (15, 200)]


def _age_band(age: pd.Series) -> pd.Series:
    out = pd.Series("", index=age.index, dtype=object)
    for a, b in AGE_BANDS:
        out[age.between(a, b)] = f"{a}-{b}" if b < 200 else f"{a}+"
    return out


def _groups(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({"fuel_group": df["fuel_type"].map(FUEL_GROUP).fillna("petrol"),
                         "age_band": _age_band(df["car_age"])}, index=df.index)


def measure(df: pd.DataFrame, target_year: int, matched_power: bool = False) -> pd.DataFrame:
    """One row per (older listing year, fuel group, age band): the factor that brings that year's prices to
    `target_year`, with the evidence behind it (matched cells and listings).
    `matched_power` (eu_v10): cells also match on power (8% steps) and weigh by the evidence of both sides
    (300 old ads against 3 new ones are about 3 ads' worth). Without it, matched 2025 diesels had 10% less
    power than the 2023 ones, which read as a price fall."""
    rows = []
    d = df.assign(km_band=(df["mileage"] // 25_000).clip(upper=12), **_groups(df))
    cell = ["manufacturer", "model_line", "variant_tier", "car_age", "fuel_type", "km_band"]
    min_side, shrink = MIN_PER_SIDE, SHRINK
    if matched_power:
        d["power_step"] = (np.log(d["engine_hp"].clip(lower=30)) / np.log(1.08)).round()
        cell, min_side, shrink = cell + ["power_step"], 1, SHRINK_POWER
    g = d.groupby(cell + ["listing_year"])["price"].agg(["median", "size"]).reset_index()
    new = g[g["listing_year"] == target_year]
    for year in sorted(set(d["listing_year"]) - {target_year}):
        old = g[g["listing_year"] == year]
        m = old.merge(new, on=cell, suffixes=("_old", "_new"))
        m = m[(m["size_old"] >= min_side) & (m["size_new"] >= min_side)].copy()
        if m.empty:
            continue
        m["lr"] = np.log(m["median_new"] / m["median_old"])
        m["w"] = 1 / (1 / m["size_old"] + 1 / m["size_new"]) if matched_power else m["size_old"] + m["size_new"]
        m = m.join(_groups(m))
        overall = np.average(m["lr"], weights=m["w"])
        for (fg, ab), s in m.groupby(["fuel_group", "age_band"]):
            lr = (np.sum(s["w"] * s["lr"]) + shrink * overall) / (s["w"].sum() + shrink)
            rows.append({"listing_year": year, "fuel_group": fg, "age_band": ab, "factor": float(np.exp(lr)),
                         "raw_shift_pct": float(np.expm1(np.average(s["lr"], weights=s["w"])) * 100),
                         "cells": int(len(s)), "listings": int(s["w"].sum())})
        rows.append({"listing_year": year, "fuel_group": "*", "age_band": "*", "factor": float(np.exp(overall)),
                     "raw_shift_pct": float(np.expm1(overall) * 100), "cells": int(len(m)),
                     "listings": int(m["w"].sum())})
    return pd.DataFrame(rows)


def apply(df: pd.DataFrame, target_year: int, log_path: Path | None = None, matched_power: bool = False) -> pd.DataFrame:
    """Measure the factors on the train rows and multiply every older listing's price by its group's factor
    (the year's overall factor where a group had no matched cells)."""
    fit_on = df[df["split"] == "train"] if "split" in df.columns else df
    table = measure(fit_on, target_year, matched_power)
    if log_path is not None and not table.empty:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        table.round(4).to_csv(log_path, index=False, encoding="utf-8-sig")
    out = df.copy()
    if "price_listed" not in out.columns:              # the country index may have run first
        out["price_listed"] = out["price"]
    if table.empty:
        out.attrs["price_index"] = {}
        return out
    grp = _groups(out)
    key = pd.MultiIndex.from_arrays([out["listing_year"], grp["fuel_group"], grp["age_band"]])
    by_cell = table.set_index(["listing_year", "fuel_group", "age_band"])["factor"]
    overall = table[table["fuel_group"] == "*"].set_index("listing_year")["factor"]
    factor = pd.Series(by_cell.reindex(key).to_numpy(), index=out.index)
    factor = factor.fillna(out["listing_year"].map(overall))
    factor[out["listing_year"] == target_year] = 1.0
    out["price"] = (out["price"] * factor.fillna(1.0)).round(0)
    out.attrs["price_index"] = {"rows_adjusted": int((factor.fillna(1.0) != 1.0).sum()),
                                "factors": table.round(4).to_dict("records")}
    return out
