"""Bring Dutch, Austrian and French listings to German price level (eu_v10 candidate, 2026-12-22).

The AutoScout24 2025 data comes from 7 countries, and the model has no country field (user
decision: one market, "German prices, 2025", is what the site quotes). The same car, at the same age
and mileage, asks about the same in Italy, Spain and Belgium as in Germany (within 1-2%; those
are left alone, "don't fix what isn't broken"). Three countries are clearly higher, and not by
one constant:
    NL  about +13% almost everywhere (the BPM registration tax hits nearly every petrol and
        diesel car), electric cars +4%
    AT  rises with power: under 130 hp about 0%, 450+ hp +18% (NoVA, steep in CO2); electric 0%
    FR  rises with power: under 130 hp -6%, 450+ hp +14% (the CO2 malus)
EVs are exempt from those taxes and their gap is near zero, which is the tax showing up in the
data. Measured in the session of 2026-12-22 (random halves of the cells agree within 1-2 points).

How the factors are measured (the same recipe as src/price_index.py):
- cells: make, model line, version level, age at listing, fuel, 25k km band, with at least
  MIN_PER_SIDE listings in the country and in Germany (AutoScout24 DE plus Germany 2023, which
  is already on 2025 level when this runs)
- train rows only
- the log price ratio per (country x fuel group x power band), each cell weighted by the
  smaller side's listings, shrunk towards the country x fuel figure, which is shrunk towards the country's
  overall figure (SHRINK listings' worth each), so a thin group can't get a wild factor
Each listing in those countries is divided by its group's factor; the listed price stays in
`price_listed`. Listings with no power use their country x fuel factor.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .price_index import FUEL_GROUP

COUNTRIES = ("NL", "AT", "FR")
MIN_PER_SIDE = 3
SHRINK = 60            # listings' worth of pull towards the parent figure
HP_BANDS = [0, 130, 200, 300, 450, 10_000]
HP_LABELS = ["<130", "130-199", "200-299", "300-449", "450+"]
CELL = ["manufacturer", "model_line", "variant_tier", "car_age", "fuel_type", "km_band"]


def _country(df: pd.DataFrame) -> pd.Series:
    """The listing's country: Germany 2023 is all German; AutoScout24 carries country_code."""
    cc = df["country_code"].astype(str) if "country_code" in df.columns else pd.Series("", index=df.index)
    return cc.where(df["source"] != "de2023", "DE")


def _hp_band(hp: pd.Series) -> pd.Series:
    return pd.cut(hp, HP_BANDS, labels=HP_LABELS, right=False).astype(object).fillna("?")


def measure(df: pd.DataFrame, countries=COUNTRIES, same_market: bool = False) -> pd.DataFrame:
    """One row per (country, fuel group, power band) plus the (country, fuel group, '*') and
    (country, '*', '*') parents: the factor = how much higher that country asks than Germany."""
    d = df.assign(cc=_country(df), km_band=(df["mileage"] // 25_000).clip(upper=12),
                  fuel_group=df["fuel_type"].map(FUEL_GROUP).fillna("petrol"))
    # `same_market`: only AutoScout24 Germany as the reference, so this can run before the 2023 prices are indexed
    german = (d["cc"] == "DE") & (d["source"] != "de2023") if same_market else d["cc"] == "DE"
    ref = d[german].groupby(CELL)["price"].agg(med_de="median", n_de="size")
    rows = []
    for c in countries:
        g = (d[d["cc"] == c].groupby(CELL)
             .agg(med=("price", "median"), n=("price", "size"), hp=("engine_hp", "median"),
                  fuel_group=("fuel_group", "first")))
        m = g.join(ref, how="inner")
        m = m[(m["n"] >= MIN_PER_SIDE) & (m["n_de"] >= MIN_PER_SIDE)].copy()
        if m.empty:
            continue
        m["lr"] = np.log(m["med"] / m["med_de"])
        # evidence = the smaller side: 3 Dutch listings against 300 German ones are 3 listings' worth
        m["w"] = np.minimum(m["n"], m["n_de"])
        m["hp_band"] = _hp_band(m["hp"])

        def row(fg, hb, s, parent):
            raw = np.average(s["lr"], weights=s["w"])
            lr = (np.sum(s["w"] * s["lr"]) + SHRINK * parent) / (s["w"].sum() + SHRINK) if parent is not None else raw
            rows.append({"country": c, "fuel_group": fg, "hp_band": hb, "factor": float(np.exp(lr)),
                         "raw_gap_pct": float(np.expm1(raw) * 100), "cells": int(len(s)),
                         "listings": int(s["w"].sum())})
            return lr

        overall = row("*", "*", m, None)
        for fg, s in m.groupby("fuel_group"):
            fuel_lr = row(fg, "*", s, overall)
            for hb, t in s.groupby("hp_band"):
                if hb != "?":
                    row(fg, hb, t, fuel_lr)
    return pd.DataFrame(rows)


def apply(df: pd.DataFrame, log_path: Path | None = None, countries=COUNTRIES, same_market: bool = False) -> pd.DataFrame:
    """Measure on the train rows and divide those countries' prices by their group's factor (the
    country x fuel factor without a power, the country's overall factor for a fuel never matched)."""
    fit_on = df[df["split"] == "train"] if "split" in df.columns else df
    table = measure(fit_on, countries, same_market)
    if log_path is not None and not table.empty:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        table.round(4).to_csv(log_path, index=False, encoding="utf-8-sig")
    out = df.copy()
    if "price_listed" not in out.columns:
        out["price_listed"] = out["price"]
    if table.empty:
        out.attrs["country_index"] = {}
        return out
    cc = _country(out)
    fg = out["fuel_type"].map(FUEL_GROUP).fillna("petrol")
    hb = _hp_band(out["engine_hp"])
    t = table.set_index(["country", "fuel_group", "hp_band"])["factor"]
    star = pd.Series("*", index=out.index)

    def look(*keys):
        return pd.Series(t.reindex(pd.MultiIndex.from_arrays(list(keys))).to_numpy(), index=out.index)

    f = look(cc, fg, hb).fillna(look(cc, fg, star)).fillna(look(cc, star, star))
    f[~cc.isin(countries)] = 1.0
    f = f.fillna(1.0)
    out["country_factor"] = f
    out["price"] = (out["price"] / f).round(0)
    out.attrs["country_index"] = {"rows_adjusted": int((f != 1.0).sum()), "factors": table.round(4).to_dict("records")}
    return out
