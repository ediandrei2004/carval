"""
Price ranges: multi-quantile XGBoost (q10 / q50 / q90) + conformal calibration.

1. Fit eu_v4's setup with a quantile objective on TRAIN; compare its median
   (q50) with eu_v4's point prediction on VAL (full and minimal form).
2. Support = how many comparable training listings exist for a car: same make,
   model line and variant tier, model year within ±2. Buckets:
       unseen brand · unseen line · 0 · 1-9 · 10-49 · 50-199 · 200+
3. Conformalized quantile regression (Romano et al. 2019), per support bucket
   and form completeness (engine given or not): on VAL, the score
   s = max(log q10 - log y, log y - log q90); the bucket's widening Q is the
   ceil((n+1)·0.8)/n quantile of s, and the interval becomes
   [q10·e^-Q, q90·e^Q]. Then coverage is checked on TEST, which never
   influenced anything.
4. Unseen lines / brands get their scores from leave-one-line-out and
   leave-one-brand-out runs (the line or brand removed from training).

Usage:
    python -m src.experiment_ranges   -> reports/ranges_experiment.{md,json}
"""
from dataclasses import replace
from datetime import datetime
from pathlib import Path
import json
import math
import time

import numpy as np
import pandas as pd

from .config import CONFIGS, EU_V4_CONFIG
from .data_loading_eu import load_eu_enriched
from .evaluate_eu import _fmt_table
from .evaluation import assign_split, mask_to_form, price_metrics
from .train_eu import fit_eu_model

REPORTS_DIR = Path("reports")
QUANTILES = [0.1, 0.5, 0.9]
TARGET = 0.8
BUCKETS = ["unseen brand", "unseen line", "0", "1-9", "10-49", "50-199", "200+"]
LOLO_LINES, LOBO_BRANDS = 25, ["Volvo", "Suzuki", "Honda", "Hyundai", "Maserati", "Rolls-Royce", "Ford"]

QUANTILE_CONFIG = replace(EU_V4_CONFIG, version_tag="eu_v5", model_params={
    **EU_V4_CONFIG.model_params, "objective": "reg:quantileerror", "quantile_alpha": np.array(QUANTILES)})


def _feats(cfg):
    return cfg.numeric_features + cfg.categorical_features


def predict_quantiles(model, X) -> np.ndarray:
    return np.sort(np.asarray(model.predict(X)), axis=1)      # guard against crossing quantiles


def support_table(train: pd.DataFrame) -> dict:
    """(make, line, tier) → {year: count} from the training rows."""
    t = train.groupby(["manufacturer", "model_line", "variant_tier", "year"]).size()
    out = {}
    for (mk, line, tier, year), n in t.items():
        out.setdefault((mk, line, int(tier)), {})[int(year)] = int(n)
    return out


def support_bucket(make, line, tier, year, table, brands, lines) -> str:
    if make not in brands:
        return "unseen brand"
    if (make, line) not in lines:
        return "unseen line"
    years = table.get((make, line, int(tier)), {})
    n = sum(years.get(y, 0) for y in range(int(year) - 2, int(year) + 3))
    if n == 0:
        return "0"
    return "1-9" if n < 10 else "10-49" if n < 50 else "50-199" if n < 200 else "200+"


def scores(q: np.ndarray, y: np.ndarray) -> np.ndarray:
    ly = np.log1p(y)
    return np.maximum(np.log1p(q[:, 0]) - ly, ly - np.log1p(q[:, 2]))


def conformal_q(s: np.ndarray, target: float = TARGET) -> float:
    n = len(s)
    if n == 0:
        return float("nan")
    level = min(math.ceil((n + 1) * target) / n, 1.0)
    return float(np.quantile(s, level, method="higher"))


def enforce_monotone(calib: dict, scen: str) -> None:
    """Less support never gets a narrower range: '0' (line known, this version or
    these years never seen) is treated like an unseen line, then each thinner
    bucket gets at least the widening of the thicker one before it."""
    calib[(scen, "0")] = max(calib[(scen, "0")], calib[(scen, "unseen line")])
    order = ["200+", "50-199", "10-49", "1-9", "0", "unseen line", "unseen brand"]
    for thicker, thinner in zip(order, order[1:]):
        calib[(scen, thinner)] = max(calib[(scen, thinner)], calib[(scen, thicker)])


def widen(q: np.ndarray, Q) -> np.ndarray:
    Q = np.asarray(Q, dtype=float)
    lo = np.expm1(np.log1p(q[:, 0]) - Q)
    hi = np.expm1(np.log1p(q[:, 2]) + Q)
    return np.column_stack([lo, q[:, 1], hi])


def interval_stats(q, y) -> dict:
    inside = (y >= q[:, 0]) & (y <= q[:, 2])
    width = (q[:, 2] - q[:, 0]) / q[:, 1]
    return {"n": int(len(y)), "coverage": float(inside.mean() * 100) if len(y) else float("nan"),
            "median_width_pct": float(np.median(width) * 100) if len(y) else float("nan")}


def run():
    t0 = time.time()
    df = load_eu_enriched()
    df["split"] = assign_split(df["id"])
    train, val, test = (df[df.split == s] for s in ["train", "val", "test"])
    qcfg, pcfg = QUANTILE_CONFIG, CONFIGS["eu_v4"]

    print("[ranges] fitting quantile model and eu_v4 on train ...")
    qmodel = fit_eu_model(qcfg, train)
    pmodel = fit_eu_model(pcfg, train)

    table = support_table(train)
    brands, lines = set(train.manufacturer), set(zip(train.manufacturer, train.model_line))
    rows, parts = [], {}
    for name, part in [("val", val), ("test", test)]:
        b = [support_bucket(*r, table, brands, lines) for r in
             zip(part.manufacturer, part.model_line, part.variant_tier, part.year)]
        for scen, keep in [("full form", True), ("minimal form", False)]:
            Xq = mask_to_form(part[_feats(qcfg)], keep)
            q = predict_quantiles(qmodel, Xq)
            p = pmodel.predict(mask_to_form(part[_feats(pcfg)], keep))
            parts[(name, scen)] = {"q": q, "y": part.price.to_numpy(), "bucket": np.array(b)}
            if name == "val":
                rows.append({"model": "eu_v4 (point)", "scenario": scen, **price_metrics(part.price, p)})
                rows.append({"model": "quantile q50", "scenario": scen, **price_metrics(part.price, q[:, 1])})
    point_vs_median = pd.DataFrame(rows)
    print(point_vs_median[["model", "scenario", "mae", "mdape", "within_10"]].round(2).to_string(index=False))

    # unseen lines / brands: scores from models that never saw them (full form, val+test rows of them)
    print("[ranges] leave-one-line-out / leave-one-brand-out for unseen cars ...")
    unseen_scores = {"unseen line": [], "unseen brand": []}
    sizes = df.groupby(["manufacturer", "model_line"]).size()
    mid = sizes[(sizes >= 100) & (sizes <= 2000)].sort_values()
    lolo = list(mid.index[::max(len(mid) // LOLO_LINES, 1)][:LOLO_LINES])
    for kind, groups in [("unseen line", lolo), ("unseen brand", LOBO_BRANDS)]:
        for g in groups:
            if kind == "unseen line":
                mk, ln = g
                held = df[(df.manufacturer == mk) & (df.model_line == ln)]
                tr = train[~((train.manufacturer == mk) & (train.model_line == ln))]
            else:
                held = df[df.manufacturer == g]
                tr = train[train.manufacturer != g]
            m = fit_eu_model(qcfg, tr)
            q = predict_quantiles(m, held[_feats(qcfg)])
            unseen_scores[kind].append(scores(q, held.price.to_numpy()))
            print(f"    {kind}: {g} (n={len(held)})")

    # calibrate on val per (bucket, form); minimal-form buckets fall back to full-form if too small
    calib = {}
    for scen in ["full form", "minimal form"]:
        v = parts[("val", scen)]
        s = scores(v["q"], v["y"])
        for bk in BUCKETS:
            if bk in unseen_scores and unseen_scores[bk]:
                ss = np.concatenate(unseen_scores[bk])
                if scen == "minimal form":                      # no engine info → add the val penalty gap
                    gap = conformal_q(s) - conformal_q(scores(parts[("val", "full form")]["q"], parts[("val", "full form")]["y"]))
                    calib[(scen, bk)] = conformal_q(ss) + max(gap, 0.0)
                else:
                    calib[(scen, bk)] = conformal_q(ss)
                continue
            sel = s[v["bucket"] == bk]
            calib[(scen, bk)] = conformal_q(sel) if len(sel) >= 30 else conformal_q(s)
        enforce_monotone(calib, scen)

    # evaluate raw vs calibrated on TEST (never used for any choice)
    rows = []
    for scen in ["full form", "minimal form"]:
        t = parts[("test", scen)]
        Q = np.array([calib[(scen, b)] for b in t["bucket"]])
        cal = widen(t["q"], Q)
        rows.append({"scenario": scen, "bucket": "ALL", "Q (log)": float(np.nan),
                     **{f"raw {k}": v for k, v in interval_stats(t["q"], t["y"]).items()},
                     **{f"calibrated {k}": v for k, v in interval_stats(cal, t["y"]).items() if k != "n"}})
        for bk in BUCKETS:
            m = t["bucket"] == bk
            if m.sum() == 0:
                rows.append({"scenario": scen, "bucket": bk, "Q (log)": calib[(scen, bk)], "raw n": 0})
                continue
            rows.append({"scenario": scen, "bucket": bk, "Q (log)": calib[(scen, bk)],
                         **{f"raw {k}": v for k, v in interval_stats(t["q"][m], t["y"][m]).items()},
                         **{f"calibrated {k}": v for k, v in interval_stats(cal[m], t["y"][m]).items() if k != "n"}})
    # unseen lines/brands: coverage of the calibrated interval on the held-out cars (in-sample for Q)
    res = pd.DataFrame(rows)
    pd.set_option("display.width", 220)
    print(res.round(3).to_string(index=False))

    REPORTS_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().isoformat(timespec="seconds")
    out = {"generated": stamp, "quantiles": QUANTILES, "target_coverage": TARGET,
           "calibration_log_Q": {f"{s}|{b}": v for (s, b), v in calib.items()},
           "point_vs_median_val": point_vs_median.to_dict(orient="records"),
           "test_coverage": res.to_dict(orient="records")}
    (REPORTS_DIR / "ranges_experiment.json").write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    md = [f"# Price ranges experiment ({stamp})", "",
          "Multi-quantile XGBoost (q10/q50/q90) on eu_v4's features, fit on train; conformal calibration",
          "(CQR, Romano et al. 2019) per support bucket and form completeness on **val**; coverage on **test**.",
          f"Target: {TARGET:.0%} of real prices inside the range.", "",
          "## Median (q50) vs eu_v4 point prediction (val)", "",
          _fmt_table(point_vs_median[["model", "scenario", "mae", "mdape", "within_10", "within_20"]]), "",
          "## Coverage on test, raw vs calibrated", "",
          "Support = training listings of the same make, line and variant tier within ±2 model years.",
          "Unseen line / brand widenings come from leave-one-line-out and leave-one-brand-out runs.", "",
          _fmt_table(res.fillna("")), ""]
    (REPORTS_DIR / "ranges_experiment.md").write_text("\n".join(md), encoding="utf-8")
    print(f"[ranges] wrote reports/ranges_experiment.{{md,json}} ({time.time() - t0:.0f}s)")
    return res, calib


if __name__ == "__main__":
    run()
