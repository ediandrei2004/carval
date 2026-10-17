"""
What the Germany 2023 dataset adds, before any model is trained on it.

    python -m src.report_de2023     (~40 s) -> reports/dataset_de2023.{md,json}

1. adapter: rows kept at each cleaning step
2. catalog link rates (line / phase / engine), next to the AutoScout24 2025 data
3. engine matcher check on AutoScout24, where the true displacement is known
4. coverage before → after, per brand and per age band
5. price level: same car, same age, 2023 vs 2025 market
6. names that still don't link (for review)
"""
import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from .catalog_link import link_listings, link_summary, resolve_lines
from .data_loading_de2023 import load_de2023_enriched
from .data_loading_eu import load_eu_enriched

REPORTS = Path(__file__).resolve().parents[1] / "reports"
AGE_BANDS = [-1, 2, 5, 10, 15, 100]
AGE_LABELS = ["0-2", "3-5", "6-10", "11-15", "16+"]


def _pct(x: float) -> str:
    return f"{x * 100:.1f}%"


def _md(df: pd.DataFrame, pct_cols=(), int_cols=()) -> str:
    d = df.copy()
    for c in pct_cols:
        d[c] = d[c].map(_pct)
    for c in int_cols:
        d[c] = d[c].map(lambda v: f"{int(v):,}")
    cols = [d.index.name or ""] + list(d.columns)
    rows = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    rows += ["| " + " | ".join([str(i)] + [str(v) for v in r]) + " |" for i, r in zip(d.index, d.values)]
    return "\n".join(rows)


def main() -> None:
    steps = {}
    de = load_de2023_enriched(report=steps)
    as24 = load_eu_enriched()
    # the 2025 data is listed in 2025; age relative to its listing date for the comparisons
    as24["car_age_listing"] = (2025 - as24["year"]).clip(lower=0)
    de["car_age_listing"] = de["car_age"]
    as24_linked = link_listings(resolve_lines(as24))

    # ── link rates ──
    link = pd.concat([link_summary(as24_linked).assign(dataset="AutoScout24 2025"),
                      link_summary(de).assign(dataset="Germany 2023")]).set_index("dataset")
    by_brand = link_summary(de, "manufacturer").head(30)

    # ── engine matcher accuracy (AutoScout24 has the real displacement) ──
    m = as24_linked[(as24_linked["engine_link"] == "matched") & as24_linked["engine_liters"].notna()]
    err = (m["cat_liters"] - m["engine_liters"]).abs()
    matcher = {"listings with power + fuel (non-electric)": int((as24_linked["engine_link"] != "electric").sum()),
               "matched to one displacement": int((as24_linked["engine_link"] == "matched").sum()),
               "checked against the true size": int(len(m)),
               "correct within 0.1 L": float((err <= 0.1).mean()),
               "correct within 0.2 L": float((err <= 0.2).mean())}

    # ── coverage ──
    cov = pd.DataFrame({"AutoScout24 2025": as24.groupby("manufacturer").size(),
                        "Germany 2023": de.groupby("manufacturer").size()}).fillna(0).astype(int)
    cov["combined"] = cov.sum(axis=1)
    cov = cov.sort_values("combined", ascending=False)
    new_brands = cov[(cov["AutoScout24 2025"] == 0) & (cov["Germany 2023"] > 0)]

    def age_table(frame):
        return (frame.assign(age=pd.cut(frame["car_age_listing"], AGE_BANDS, labels=AGE_LABELS))
                     .groupby(["manufacturer", "age"], observed=False).size().unstack(fill_value=0))
    a_age, d_age = age_table(as24), age_table(de)
    brands = ["Volkswagen", "Mercedes-Benz", "Audi", "BMW", "Opel", "Ford", "Skoda", "Toyota", "Renault", "Dacia"]
    age_rows = []
    for b in brands:
        a = a_age.loc[b] if b in a_age.index else pd.Series(0, index=AGE_LABELS)
        d = d_age.loc[b] if b in d_age.index else pd.Series(0, index=AGE_LABELS)
        age_rows.append([b] + [f"{int(a[l]):,} → {int(a[l] + d[l]):,}" for l in AGE_LABELS])
    age_md = ("| make | " + " | ".join(f"age {l}" for l in AGE_LABELS) + " |\n|" + "---|" * 6 + "\n"
              + "\n".join("| " + " | ".join(r) + " |" for r in age_rows))

    # ── price level: identical cells (make, line, variant tier, age at listing, 20k km band) ──
    def cells(frame):
        f = frame[frame["car_age_listing"].between(1, 15)]
        f = f.assign(km=(f["mileage"] // 20_000).clip(upper=10))
        return f.groupby(["manufacturer", "model_line", "variant_tier", "car_age_listing", "km"])["price"].agg(["median", "size"])
    both = cells(de).join(cells(as24), lsuffix="_de", rsuffix="_as", how="inner")
    both = both[(both["size_de"] >= 5) & (both["size_as"] >= 5)]
    ratio = np.log(both["median_de"] / both["median_as"])
    w = np.minimum(both["size_de"], both["size_as"])
    price_level = {"comparable cells": int(len(both)),
                   "listings in them (2023 / 2025)": [int(both["size_de"].sum()), int(both["size_as"].sum())],
                   "weighted median ratio 2023/2025": float(np.exp(np.average(ratio, weights=w))),
                   "middle 50% of cells": [float(np.exp(ratio.quantile(0.25))), float(np.exp(ratio.quantile(0.75)))]}
    by_age = (pd.DataFrame({"r": ratio, "w": w}).reset_index()
                .assign(age=lambda x: pd.cut(x["car_age_listing"], [0, 2, 5, 10, 15], labels=["1-2", "3-5", "6-10", "11-15"]))
                .groupby("age", observed=True).apply(lambda g: pd.Series({
                    "cells": len(g), "2023 vs 2025": f"{(np.exp(np.average(g['r'], weights=g['w'])) - 1) * 100:+.1f}%"}),
                    include_groups=False))

    unlinked = (de[~de["cat_line"]].groupby(["manufacturer", "model_line"]).size()
                  .sort_values(ascending=False).head(25).rename("listings").to_frame())
    unlinked.index = [f"{m} {l}" for m, l in unlinked.index]
    unlinked.index.name = "make / line"

    # ── write ──
    stamp = datetime.now().isoformat(timespec="seconds")
    md = [f"# Germany 2023 dataset: link and coverage report\n\n_generated {stamp} by `python -m src.report_de2023`_\n",
          "**Source:** *Germany Used Cars Dataset 2023*, Kaggle user wspirat, licence CC0 1.0 (public domain). "
          "AutoScout24 Germany listings scraped in 2023. Adapter: `src/data_loading_de2023.py`; "
          "catalog link: `src/catalog_link.py`; listing-name aliases: `data/reference/listing_aliases.csv`.\n",
          "## 1. Cleaning\n", "| step | rows |\n|---|---|"] + [f"| {k} | {v:,} |" for k, v in steps.items()]
    md += ["\nBroken rows are shifted one column over in the source file; they fail the numeric parses. "
           "Missing in this dataset (left unknown, like a blank form field): engine size (filled from the catalog, below), "
           "body type, interior colour, equipment, owners, drivetrain (set to 4WD only when the description says "
           "quattro / xDrive / 4MATIC / 4MOTION / Allrad / 4x4).\n",
           "## 2. Catalog link\n",
           "line = model line in the catalog · phase = a dated facelift phase covers the year (±1) · "
           "engine = exactly one catalog displacement fits power (±3%), fuel family and year · "
           "ambiguous = several displacements fit (size left unknown) · electric = no displacement to find\n",
           _md(link, pct_cols=["line", "phase", "engine", "ambiguous", "no_match", "electric"], int_cols=["rows"]),
           "\n### Germany 2023 per brand (top 30)\n",
           _md(by_brand, pct_cols=["line", "phase", "engine", "ambiguous", "no_match", "electric"], int_cols=["rows"]),
           "\n## 3. Is the engine match right?\n",
           "Tested on the AutoScout24 2025 data, which states the real displacement:\n",
           "| | |\n|---|---|"] + [f"| {k} | {_pct(v) if isinstance(v, float) else f'{v:,}'} |" for k, v in matcher.items()]
    md += ["\nPart of the remaining misses are errors in the listings themselves (e.g. a BMW listed with 29.9 L).\n",
           "## 4. Coverage before → after\n",
           f"Brands with no listings before: **{len(new_brands)}** "
           f"({', '.join(f'{b} {n:,}' for b, n in new_brands['Germany 2023'].head(15).items())}…)\n",
           _md(cov.head(30), int_cols=list(cov.columns)),
           "\n### Age at listing, before → after\n", age_md,
           "\n## 5. Price level: 2023 vs 2025 market\n",
           "Same make, model line, version tier, age at listing and 20k-km band; cells with at least 5 listings on both sides.\n",
           "| | |\n|---|---|",
           f"| comparable cells | {price_level['comparable cells']:,} |",
           f"| listings in them (2023 / 2025) | {price_level['listings in them (2023 / 2025)'][0]:,} / {price_level['listings in them (2023 / 2025)'][1]:,} |",
           f"| 2023 price relative to 2025 (weighted median) | {(price_level['weighted median ratio 2023/2025'] - 1) * 100:+.1f}% |",
           f"| middle 50% of cells | {(price_level['middle 50% of cells'][0] - 1) * 100:+.1f}% to {(price_level['middle 50% of cells'][1] - 1) * 100:+.1f}% |",
           "\n" + _md(by_age),
           "\nIf the two markets differ, a model trained on both needs to know when a listing was made "
           "(`listing_year`), and age has to be measured at the listing date, not today.\n",
           "## 6. Still unlinked (top 25)\n",
           "Mostly commercial vans, which the catalog source doesn't cover, and the VW California camper (left out on purpose).\n",
           _md(unlinked, int_cols=["listings"])]
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "dataset_de2023.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (REPORTS / "dataset_de2023.json").write_text(json.dumps({
        "generated": stamp, "cleaning": steps, "link": link.reset_index().to_dict("records"),
        "matcher_check": matcher, "coverage": cov.reset_index(names="make").to_dict("records"),
        "price_level": price_level}, indent=2, default=str), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
