"""
Where does eu_v6 go wrong on the German brands? Picks the next thing to fix.

    python -m src.diagnose_german     (~6 min on GPU the first time; the val predictions are cached)
        -> reports/german_brands_diagnosis.{md,json}

Uses eu_v6 fit on TRAIN only and scored on VAL (tuning decisions use val), full
form and minimal form. The predictions are cached in
data/processed/eu_v6_val_predictions.pkl so later analyses don't need a refit.

Breakdowns for BMW, Mercedes-Benz, Audi, Porsche, Volkswagen, Opel:
  - make × age at listing
  - generation known / unknown, per make
  - version tier × age (are old performance cars underpriced?)
  - each group's share of the total euro error
  - worst lines/generations among old cars, with the direction of the error
"""
import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from .config import CONFIGS
from .data_sources import load_training_frame
from .evaluation import assign_split, mask_to_form

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
CACHE = ROOT / "data" / "processed" / "eu_v6_val_predictions.pkl"
GERMAN = ["BMW", "Mercedes-Benz", "Audi", "Porsche", "Volkswagen", "Opel"]
AGE_BANDS = [-1, 2, 5, 10, 15, 20, 100]
AGE_LABELS = ["0-2", "3-5", "6-10", "11-15", "16-20", "21+"]
TIERS = {0: "base", 1: "sport", 2: "performance", 3: "halo"}


def val_predictions() -> pd.DataFrame:
    """Val rows with eu_v6 (train-only) predictions for both form scenarios; cached."""
    if CACHE.exists():
        return pd.read_pickle(CACHE)
    from .train_eu import fit_eu_model, predict_point
    cfg = CONFIGS["eu_v6"]
    cols = cfg.numeric_features + cfg.categorical_features
    df = load_training_frame(cfg.sources)
    df["split"] = assign_split(df["id"])
    train, val = df[df["split"] == "train"], df[df["split"] == "val"].copy()
    print(f"fitting eu_v6 on train ({len(train):,} rows) ...", flush=True)
    model = fit_eu_model(cfg, train)
    val["pred_full"] = predict_point(model, mask_to_form(val[cols], True))
    val["pred_min"] = predict_point(model, mask_to_form(val[cols], False))
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    val.to_pickle(CACHE)
    return val


def _stats(g: pd.DataFrame, pred: str, total_abs: float) -> pd.Series:
    err = g[pred] - g["price"]
    ape = err.abs() / g["price"]
    return pd.Series({
        "n": len(g),
        "MdAPE": ape.median() * 100,
        "bias": np.expm1(np.median(np.log(g[pred] / g["price"]))) * 100,   # + = model too high
        "MAE": err.abs().mean(),
        "share of error": err.abs().sum() / total_abs * 100,
    })


def _table(df, by, pred, total_abs, min_n=30) -> pd.DataFrame:
    t = df.groupby(by, observed=True).apply(lambda g: _stats(g, pred, total_abs), include_groups=False)
    return t[t["n"] >= min_n]


def _md(t: pd.DataFrame) -> str:
    t = t.reset_index()
    out = ["| " + " | ".join(map(str, t.columns)) + " |", "|" + "---|" * len(t.columns)]
    for r in t.itertuples(index=False):
        cells = []
        for c, v in zip(t.columns, r):
            if c == "n":
                cells.append(f"{int(v):,}")
            elif c == "MAE":
                cells.append(f"EUR {v:,.0f}")
            elif c == "bias":
                cells.append(f"{v:+.1f}%")
            elif isinstance(v, float):
                cells.append(f"{v:.1f}%")
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def main():
    val = val_predictions()
    val["age band"] = pd.cut(val["car_age"], AGE_BANDS, labels=AGE_LABELS)
    val["generation"] = np.where(val["gen_code"].astype(str) == "unknown", "unknown", "known")
    val["version"] = val["variant_tier"].map(TIERS)
    de = val[val["manufacturer"].isin(GERMAN)].copy()
    other = val[~val["manufacturer"].isin(GERMAN)]

    stamp = datetime.now().isoformat(timespec="seconds")
    md = [f"# German brands: where does eu_v6 go wrong?\n\n_generated {stamp} by `python -m src.diagnose_german`; "
          "eu_v6 fit on train, scored on val_\n",
          "MdAPE = median % error · bias = median over/under-pricing (+ = model too high) · "
          "share of error = this group's part of all German-brand euro error.\n"]
    out = {"generated": stamp}

    for pred, scen in [("pred_full", "full form"), ("pred_min", "minimal form")]:
        total = (de[pred] - de["price"]).abs().sum()
        overall = pd.DataFrame({"German brands": _stats(de, pred, total),
                                "other brands": _stats(other, pred, (other[pred] - other["price"]).abs().sum())}).T
        md += [f"## {scen}\n", _md(overall), ""]
        out[f"{scen}|overall"] = overall.reset_index().to_dict("records")
        if scen == "minimal form":
            break   # the detailed breakdowns use the full form; minimal-form only for the headline
        sections = [
            ("by make", "manufacturer"),
            ("by age at listing", "age band"),
            ("by make and age", ["manufacturer", "age band"]),
            ("generation known vs unknown, by make", ["manufacturer", "generation"]),
            ("by version tier and age", ["version", "age band"]),
        ]
        for title, by in sections:
            t = _table(de, by, pred, total)
            out[f"{scen}|{title}"] = t.reset_index().astype({c: str for c in t.index.names}).to_dict("records")
            md += [f"### {title}\n", _md(t), ""]

        old = de[de["car_age"] >= 16]
        t = _table(old, ["manufacturer", "model_line", "gen_code", "version"], pred, total, min_n=15)
        t = t.sort_values("MdAPE", ascending=False).head(25)
        md += ["### old cars (16+ years): the 25 worst groups (at least 15 val cars)\n", _md(t), ""]
        out[f"{scen}|old worst"] = t.reset_index().to_dict("records")

        vw = val[val["manufacturer"].isin(["Volkswagen", "Skoda", "Seat", "Audi", "Opel", "BMW", "Mercedes-Benz"])]
        vwt = _table(vw, ["manufacturer", "generation"], pred, (vw[pred] - vw["price"]).abs().sum())
        md += ["### VW group vs brands with curated generations (all ages)\n", _md(vwt), ""]

    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "german_brands_diagnosis.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (REPORTS / "german_brands_diagnosis.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
