"""
Compare two multi-source models on the same test cars, each fed the way the API
feeds it (its own pinned generation table).

    python -m src.compare_models eu_v6 eu_v7     (~3 min)
        -> reports/compare_<old>_<new>.{md,json}

Breakdowns: dataset, brand group (VW / Skoda / Seat / Opel, the premium four,
the rest), changeover-year cars (a year in which the line switched generation)
and age at listing. Prices are the calibrated median; bands are the conformal
80% bands.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from . import ranges as R
from .config import CONFIGS
from .data_sources import load_training_frame
from .evaluation import AGE_BAND_LABELS, AGE_BANDS, assign_split, mask_to_form, price_metrics
from .generations import assign_generations, load_generations, pinned_path
from .train_eu import _buckets

MODELS = Path(__file__).resolve().parents[1] / "models"
REPORTS = Path(__file__).resolve().parents[1] / "reports"
VW_OPEL = {"Volkswagen", "Skoda", "Seat", "Opel"}
PREMIUM = {"BMW", "Mercedes-Benz", "Audi", "Porsche"}


def _changeover(gens: pd.DataFrame) -> set:
    out = set()
    for (mk, line), s in gens.groupby(["make", "model_line"]):
        for r in s.itertuples():
            if ((s["gen_start"] < r.gen_start) & (s["gen_end"].fillna(2100) >= r.gen_start)).any():
                out.add((mk, line, int(r.gen_start)))
    return out


def _predict(tag: str, test: pd.DataFrame) -> dict:
    cfg = CONFIGS[tag]
    model = joblib.load(MODELS / f"model_{tag}.pkl")
    ranges = json.loads((MODELS / f"model_{tag}.ranges.json").read_text(encoding="utf-8"))
    # this model's own generation table: a model never sees generations it wasn't trained on
    part = assign_generations(test, load_generations(pinned_path(tag)))
    X = part[cfg.numeric_features + cfg.categorical_features]
    buckets = _buckets(ranges["support_table"], part)
    out = {}
    for scen, keep in [("full form", True), ("minimal form", False)]:
        q = R.sort_quantiles(np.asarray(model.predict(mask_to_form(X, keep))))
        Q80 = np.array([ranges["calibration"][f"80|{scen}|{b}"] for b in buckets])
        Q50 = np.array([ranges["calibration"][f"50|{scen}|{b}"] for b in buckets])
        out[scen] = R.widen(q, Q80, Q50)
    return out


def _row(y, cal) -> dict:
    m = price_metrics(y, cal[:, 2])
    return {"n": m["n"], "MAE": m["mae"], "MdAPE": m["mdape"], "within 10%": m["within_10"],
            "80% covers": R.band_coverage(cal, y, "80")["coverage"]}


def main(old: str, new: str):
    df = load_training_frame(CONFIGS[new].sources)
    test = df[assign_split(df["id"]) == "test"].reset_index(drop=True)
    preds = {tag: _predict(tag, test) for tag in (old, new)}
    y = test["price"].to_numpy()

    co = _changeover(load_generations(pinned_path(new)))
    is_co = np.array([(m, l, int(yr)) in co for m, l, yr in zip(test["manufacturer"], test["model_line"], test["year"])])
    group = np.where(test["manufacturer"].isin(VW_OPEL), "VW / Skoda / Seat / Opel",
                     np.where(test["manufacturer"].isin(PREMIUM), "BMW / Mercedes / Audi / Porsche", "other brands"))
    slices = [("all test cars", np.ones(len(test), bool))]
    slices += [(f"dataset {s}", (test["source"] == s).to_numpy()) for s in sorted(test["source"].unique())]
    slices += [(g, group == g) for g in ["VW / Skoda / Seat / Opel", "BMW / Mercedes / Audi / Porsche", "other brands"]]
    slices += [("changeover-year cars, all brands", is_co),
               ("changeover-year cars, VW / Skoda / Seat / Opel", is_co & (group == "VW / Skoda / Seat / Opel"))]
    age = pd.cut(test["car_age"], AGE_BANDS, labels=AGE_BAND_LABELS).astype(str).to_numpy()
    slices += [(f"age {a}", age == a) for a in AGE_BAND_LABELS]

    stamp = datetime.now().isoformat(timespec="seconds")
    md = [f"# {old} vs {new}\n\n_generated {stamp} by `python -m src.compare_models {old} {new}`; same test cars, "
          "each model with its own generation table_\n"]
    out = {"generated": stamp}
    for scen in ["full form", "minimal form"]:
        md += [f"## {scen}\n", f"| cars | n | MAE {old} | MAE {new} | change | MdAPE {old} | MdAPE {new} | 80% band covers ({new}) |",
               "|---|---|---|---|---|---|---|---|"]
        for name, m in slices:
            if m.sum() < 50:
                continue
            a, b = _row(y[m], preds[old][scen][m]), _row(y[m], preds[new][scen][m])
            out[f"{scen}|{name}"] = {old: a, new: b}
            md.append(f"| {name} | {a['n']:,} | EUR {a['MAE']:,.0f} | EUR {b['MAE']:,.0f} | {(b['MAE'] / a['MAE'] - 1) * 100:+.1f}% "
                      f"| {a['MdAPE']:.2f}% | {b['MdAPE']:.2f}% | {b['80% covers']:.1f}% |")
        md.append("")
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / f"compare_{old}_{new}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (REPORTS / f"compare_{old}_{new}.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main(*(sys.argv[1:3] if len(sys.argv) >= 3 else ("eu_v6", "eu_v7")))
