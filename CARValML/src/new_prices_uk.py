"""
New-car list prices per model line and year, from the DVM-CAR tables (2026-12-22).

DVM-CAR (deepvisualmarketing.github.io, the dataset behind the photo model) ships the UK
entry price (cheapest version, GBP) of 647 models for every year 1998-2021. The price model
never learns from UK prices (user rule): this is only a hint about the car, "an A8 started at
about 2.3x an A4", for lines the model saw few listings of. Licence: the project page says
CC BY-NC 4.0, research/education only, so a paid app would need another source.

Two forms per (make, model line, year):
    entry_gbp, entry_eur   the price, and in euros at that year's ECB average rate (for people:
                           "about EUR 45,000 new"). Makers set UK prices in pounds and don't move
                           them with the exchange rate, so the euro figure swings with the pound
                           (a weak 2009 pound makes 2009 cars look cheap in euros).
    entry_rel              entry price / the median entry price of all models that year: free of
                           currency and inflation, the form the price model should read.
Years after a line's last DVM year (DVM stops at 2021, many lines at 2018) carry the last known
price forward to 2025, and the 3 years before its first one take the first price (`carried` =
years borrowed, 0 = DVM's own price). The relative price changes little across generations.

    .venv\\Scripts\\python.exe -m src.new_prices_uk   -> data/reference/new_prices_uk.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from .catalog_link import LineResolver, _line_key

DVM = Path(__file__).resolve().parents[2] / "CARValCNN" / "data" / "raw" / "dvm" / "tables"
OUT = Path(__file__).resolve().parents[1] / "data" / "reference" / "new_prices_uk.csv"
LAST_YEAR = 2025
CARRY_BACK = 3         # and fill this many years before its first one (1995-97 cars)

# ECB reference rate, yearly average, GBP per EUR (data-api.ecb.europa.eu, series
# EXR.A.GBP.EUR.SP00.A, fetched 2026-12-22). Before 1999 there is no euro rate: 1999's is used.
GBP_PER_EUR = {
    1999: 0.6587, 2000: 0.6095, 2001: 0.6219, 2002: 0.6288, 2003: 0.6920, 2004: 0.6787,
    2005: 0.6838, 2006: 0.6817, 2007: 0.6843, 2008: 0.7963, 2009: 0.8909, 2010: 0.8578,
    2011: 0.8679, 2012: 0.8109, 2013: 0.8493, 2014: 0.8061, 2015: 0.7258, 2016: 0.8195,
    2017: 0.8767, 2018: 0.8847, 2019: 0.8778, 2020: 0.8897, 2021: 0.8596, 2022: 0.8528,
    2023: 0.8698, 2024: 0.8466, 2025: 0.8568,
}
GBP_PER_EUR.update({y: GBP_PER_EUR[1999] for y in range(1990, 1999)})

MAKES = {"Vauxhall": "Opel", "SKODA": "Skoda", "SEAT": "Seat", "Smart": "smart", "Ssangyong": "SsangYong",
         "Mg": "MG", "Tvr": "TVR", "Ds": "DS", "Alfa romeo": "Alfa Romeo", "Aston martin": "Aston Martin",
         "Land rover": "Land Rover", "Rolls-royce": "Rolls-Royce", "Bmw": "BMW", "Mercedes-benz": "Mercedes-Benz",
         "MINI": "Mini"}
# DVM model names the catalog spells differently (checked by hand against lines.csv)
NAMES = {
    ("Mercedes-Benz", "A Class"): "A-Class", ("Mercedes-Benz", "B Class"): "B-Class",
    ("Mercedes-Benz", "C Class"): "C-Class", ("Mercedes-Benz", "E Class"): "E-Class",
    ("Mercedes-Benz", "S Class"): "S-Class", ("Mercedes-Benz", "CLA Class"): "CLA",
    ("Mercedes-Benz", "CLC Class"): "CLC", ("Mercedes-Benz", "GLA Class"): "GLA",
    ("Mercedes-Benz", "GLC Class"): "GLC", ("Mercedes-Benz", "GLE Class"): "GLE",
    ("Mercedes-Benz", "GLS Class"): "GLS", ("Mercedes-Benz", "GL Class"): "GL",
    ("Mercedes-Benz", "M Class"): "M-Class", ("Mercedes-Benz", "R Class"): "R-Class",
    ("Mercedes-Benz", "G Class"): "G-Class", ("Mercedes-Benz", "SL Class"): "SL",
    ("Mercedes-Benz", "V Class"): "V-Class", ("Mercedes-Benz", "Amg Gt"): "AMG GT",
    ("Volkswagen", "E-Golf"): "Golf", ("Volkswagen", "Caddy Life"): "Caddy",
    ("Volkswagen", "Caddy Maxi Life"): "Caddy", ("Ford", "Focus C-Max"): "C-Max",
    ("Mazda", "Mazda2"): "2", ("Mazda", "Mazda3"): "3", ("Mazda", "Mazda5"): "5", ("Mazda", "Mazda6"): "6",
    ("Mini", "Cooper s"): "Hatch", ("Mini", "John Cooper Works"): "Hatch",
    # UK names of cars sold under another name on the continent
    ("Mitsubishi", "Shogun"): "Pajero", ("Mitsubishi", "Shogun Pinin"): "Pajero Pinin",
    ("Kia", "Magentis"): "Optima", ("Kia", "Sedona"): "Carnival", ("Kia", "Soul EV"): "Soul",
    ("Opel", "VX220"): "Speedster", ("Opel", "Combo Tour"): "Combo",
    ("Hyundai", "i800"): "H-1", ("Hyundai", "XG30"): "XG", ("Chevrolet", "Kalos"): "Aveo",
    ("Toyota", "Land Cruiser Colorado"): "Land Cruiser", ("Toyota", "Land Cruiser Amazon"): "Land Cruiser V8",
    ("Nissan", "Qashqai+2"): "Qashqai", ("Renault", "Grand Espace"): "Espace",
    ("Citroen", "Berlingo Multispace"): "Berlingo", ("Citroen", "Nemo Multispace"): "Nemo",
    ("Peugeot", "Partner Tepee"): "Partner", ("Jaguar", "XK8"): "XK",
    ("Ferrari", "456"): "456 GT", ("Ferrari", "612"): "612 Scaglietti", ("Ferrari", "812 Superfast"): "812",
    ("Ferrari", "California"): "F149 California", ("Ferrari", "550"): "550/575M Maranello",
}


def load_entry() -> pd.DataFrame:
    p = pd.read_csv(DVM / "Price_table.csv")
    p["make"] = p["Maker"].replace(MAKES)
    resolve = LineResolver()
    lines = pd.read_csv(Path(__file__).resolve().parents[1] / "data" / "reference" / "catalog" / "lines.csv",
                        usecols=["make", "model_line"])
    known = set(_line_key(lines["make"], lines["model_line"]))
    out = []
    for (mk, gm), g in p.groupby(["make", "Genmodel"]):
        name = NAMES.get((mk, gm), gm)
        line = resolve(mk, name, name)
        ok = f"{mk}|{line}".lower() in known
        out.append(g.assign(model_line=line, in_catalog=ok, dvm_model=gm))
    p = pd.concat(out)
    # two DVM names on one line (Golf + e-Golf, Caddy + Caddy Maxi): the cheaper is the entry
    p = (p.groupby(["make", "model_line", "Year"], as_index=False)
          .agg(entry_gbp=("Entry_price", "min"), in_catalog=("in_catalog", "first"),
               dvm_model=("dvm_model", lambda s: " / ".join(sorted(set(s))))))
    return p.rename(columns={"Year": "year"})


def build() -> pd.DataFrame:
    p = load_entry()
    p = p[p["entry_gbp"] > 0]
    rows = []
    for (mk, line), g in p.groupby(["make", "model_line"]):
        g = g.set_index("year").sort_index()
        first, last = int(g.index.min()), int(g.index.max())
        g = g.reindex(range(first - CARRY_BACK, LAST_YEAR + 1))
        real = g["entry_gbp"].notna()
        g["carried"] = 0
        g.loc[g.index > last, "carried"] = g.index[g.index > last] - last
        g.loc[g.index < first, "carried"] = first - g.index[g.index < first]
        for c in ("entry_gbp", "in_catalog", "dvm_model"):
            g[c] = g[c].ffill().bfill().infer_objects()   # a gap inside DVM's years: the previous price
        g.loc[(g.index >= first) & (g.index <= last) & ~real, "carried"] = 1
        rows.append(g.reset_index().assign(make=mk, model_line=line))
    df = pd.concat(rows, ignore_index=True)
    df["entry_eur"] = (df["entry_gbp"] / df["year"].map(GBP_PER_EUR)).round(0)
    # "a typical new car that year": median over the models DVM really priced that year
    real = df[df["carried"] == 0]
    typical = real.groupby("year")["entry_gbp"].median()
    typical = typical.reindex(range(df["year"].min(), LAST_YEAR + 1)).ffill().bfill()
    df["entry_rel"] = (df["entry_gbp"] / df["year"].map(typical)).round(4)
    cols = ["make", "model_line", "year", "entry_gbp", "entry_eur", "entry_rel", "carried", "in_catalog", "dvm_model"]
    return df[cols].sort_values(["make", "model_line", "year"]).reset_index(drop=True)


if __name__ == "__main__":
    df = build()
    df.to_csv(OUT, index=False)
    lines = df.drop_duplicates(["make", "model_line"])
    print(f"{len(df):,} rows, {len(lines)} lines, {lines['in_catalog'].mean():.0%} found in the catalog -> {OUT}")
    print("not in the catalog:", ", ".join(f"{m} {l}" for m, l in
                                         lines.loc[~lines["in_catalog"], ["make", "model_line"]].values))
