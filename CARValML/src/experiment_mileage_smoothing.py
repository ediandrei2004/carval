"""
Does smoothing the price-vs-mileage curve (src/mileage_curve.py) cost accuracy?

    python -m src.experiment_mileage_smoothing [eu_v7]   (~10 min on GPU)
        -> reports/mileage_smoothing.{md,json}

1. VAL (choose): eu_v7 refit on train only; 3,000 val cars; the weight of the car's
   own mileage in the isotonic fit is tried at 1, 3, 10, 30, plus "grid only" (the
   price read between 10k grid points, no own point).
2. TEST (report): the served model, 4,000 test cars, raw vs the chosen weight
   (mileage_curve.OWN_WEIGHT), with calibrated bands, and how many raw curves rise.
"""
import json
import sys
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np

from . import mileage_curve as MC
from . import ranges as R
from .config import CONFIGS
from .data_sources import load_training_frame
from .evaluation import assign_split, mask_to_form, price_metrics
from .generations import assign_generations, load_generations, pinned_path
from .train_eu import _buckets, fit_eu_model

MODELS = Path(__file__).resolve().parents[1] / "models"
REPORTS = Path(__file__).resolve().parents[1] / "reports"
WEIGHTS = [1.0, 3.0, 10.0, 30.0]


def curve_quantiles(model, X, own_km, age):
    """Calibration-free quantiles of every car at points(own_km): list of (km, q) per car."""
    pts = [MC.points(k) for k in own_km]
    rows = X.loc[X.index.repeat([len(p) for p in pts])].copy()
    rows["mileage"] = np.concatenate(pts)
    rows["km_per_year"] = rows["mileage"].to_numpy() / np.repeat(np.maximum(age, 1), [len(p) for p in pts])
    q = R.sort_quantiles(np.asarray(model.predict(rows)))
    out, i = [], 0
    for p in pts:
        out.append((p, q[i:i + len(p)]))
        i += len(p)
    return out


def score(y, q):
    m = price_metrics(y, q[:, 2])
    return {"MAE": m["mae"], "MdAPE": m["mdape"], "within 10%": m["within_10"]}


def main(tag: str = "eu_v7"):
    cfg = CONFIGS[tag]
    cols = cfg.numeric_features + cfg.categorical_features
    gens = load_generations(pinned_path(tag))
    df = load_training_frame(cfg.sources)
    df["split"] = assign_split(df["id"])

    # ── 1. choose on val, with a model that never saw the val cars ──
    print("fitting on train for the val choice ...", flush=True)
    model_tr = fit_eu_model(cfg, df[df["split"] == "train"])
    val = assign_generations(df[df["split"] == "val"].sample(3000, random_state=5).reset_index(drop=True), gens)
    Xv, yv = mask_to_form(val[cols], True), val["price"].to_numpy()
    cv = curve_quantiles(model_tr, Xv, val["mileage"].to_numpy(), val["car_age"].to_numpy())
    raw_v = np.vstack([q[np.searchsorted(km, k)] for (km, q), k in zip(cv, val["mileage"])])
    choice = {"raw (no smoothing)": score(yv, raw_v)}
    grid_only = np.vstack([MC.at(MC.GRID, MC.smooth(MC.GRID, q[np.isin(km, MC.GRID)], -1), k)
                           for (km, q), k in zip(cv, val["mileage"])])
    choice["grid only, own km not included"] = score(yv, grid_only)
    for w in WEIGHTS:
        sm = np.vstack([MC.at(km, MC.smooth(km, q, k, w), k) for (km, q), k in zip(cv, val["mileage"])])
        choice[f"own km weight {w:g}"] = score(yv, sm)
    for k, v in choice.items():
        print(f"  val  {k:<34} MAE {v['MAE']:>6,.0f}  MdAPE {v['MdAPE']:.2f}%", flush=True)

    # ── 2. report on test with the served model and its calibrated bands ──
    model = joblib.load(MODELS / f"model_{tag}.pkl")
    ranges = json.loads((MODELS / f"model_{tag}.ranges.json").read_text(encoding="utf-8"))
    test = assign_generations(df[df["split"] == "test"].sample(4000, random_state=11).reset_index(drop=True), gens)
    buckets = _buckets(ranges["support_table"], test)
    yt = test["price"].to_numpy()
    rows, curves = [], {}
    for scen, keep in [("full form", True), ("minimal form", False)]:
        Q80 = np.array([ranges["calibration"][f"80|{scen}|{b}"] for b in buckets])
        Q50 = np.array([ranges["calibration"][f"50|{scen}|{b}"] for b in buckets])
        ct = curve_quantiles(model, mask_to_form(test[cols], keep), test["mileage"].to_numpy(), test["car_age"].to_numpy())
        ct = [(km, R.widen(q, Q80[i], Q50[i])) for i, (km, q) in enumerate(ct)]
        raw = np.vstack([q[np.searchsorted(km, k)] for (km, q), k in zip(ct, test["mileage"])])
        sm = np.vstack([MC.at(km, MC.smooth(km, q, k), k) for (km, q), k in zip(ct, test["mileage"])])
        for name, q in [("raw", raw), (f"smoothed (own km weight {MC.OWN_WEIGHT:g})", sm)]:
            rows.append({"form": scen, "price": name, **score(yt, q),
                         "80% covers": R.band_coverage(q, yt, "80")["coverage"],
                         "50% covers": R.band_coverage(q, yt, "50")["coverage"]})
        rising = sum(bool((q[1:, 2] / q[:-1, 2] - 1 > 0.005).any()) for _, q in ct)
        curves[scen] = {"raw curves rising > 0.5%": rising, "of": len(ct),
                        "median price change %": float(np.median(np.abs(sm[:, 2] / raw[:, 2] - 1)) * 100)}

    stamp = datetime.now().isoformat(timespec="seconds")
    md = [f"# Smoothing price vs mileage: does it cost accuracy?\n\n_generated {stamp} by "
          f"`python -m src.experiment_mileage_smoothing {tag}`_\n",
          "## Choice on val (eu_v7 fit on train, 3,000 val cars, full form)\n",
          "| variant | MAE | MdAPE | within 10% |", "|---|---|---|---|"]
    md += [f"| {k} | EUR {v['MAE']:,.0f} | {v['MdAPE']:.2f}% | {v['within 10%']:.1f}% |" for k, v in choice.items()]
    md += ["", "Reading the price between 10k grid points loses real steps the model learned at round mileages "
           "(99,000 vs 100,000 km), so the car's own mileage is always priced exactly and weighted in the fit.\n",
           f"## Test (served model, 4,000 test cars, own km weight {MC.OWN_WEIGHT:g})\n",
           "| form | price | MAE | MdAPE | within 10% | 80% band covers | 50% band covers |", "|---|---|---|---|---|---|---|"]
    md += [f"| {r['form']} | {r['price']} | EUR {r['MAE']:,.0f} | {r['MdAPE']:.2f}% | {r['within 10%']:.1f}% "
           f"| {r['80% covers']:.1f}% | {r['50% covers']:.1f}% |" for r in rows]
    md += ["", "| form | raw curves rising > 0.5% somewhere (0-600k km) | median change of a car's price |", "|---|---|---|"]
    md += [f"| {s} | {v['raw curves rising > 0.5%']:,} of {v['of']:,} | {v['median price change %']:.2f}% |"
           for s, v in curves.items()]
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "mileage_smoothing.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (REPORTS / "mileage_smoothing.json").write_text(json.dumps(
        {"generated": stamp, "val_choice": choice, "test": rows, "curves": curves}, indent=2), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main(*sys.argv[1:2])
