"""
Full evaluation of every model version under one protocol.

1. Versions side by side — eu_v1 (as the app served it), eu_v2, eu_v3, eu_v4,
   and the naive median baseline — each fit on TRAIN, scored on VAL and TEST,
   with the user filling every form field and only the minimum.
2. Breakdowns on TEST (full form): brand, car age, price band, rare models.
3. Unseen-model test ("does it understand cars?"): for a fixed sample of
   model lines, train without that line, then price every listing of it.

Usage:
    python -m src.evaluate_all      -> reports/full_evaluation.{md,json}
"""
from datetime import datetime
from pathlib import Path
import json
import time

import numpy as np
import pandas as pd

from .config import CONFIGS
from .data_loading_eu import load_eu_enriched
from .evaluate_eu import _naive_baseline, _fmt_table
from .evaluation import add_segments, assign_split, mask_to_form, price_metrics
from .train_eu import fit_eu_model

REPORTS_DIR = Path("reports")
VERSIONS = ["eu_v1", "eu_v2", "eu_v3", "eu_v4"]
RARE_THRESHOLD = 200
LOLO_LINES = 25
LOLO_VERSIONS = ["eu_v3", "eu_v4"]


def _predict(model, cfg, part, keep_optional):
    feats = cfg.numeric_features + cfg.categorical_features
    return model.predict(mask_to_form(part[feats], keep_optional))


def versions_side_by_side(df, train, parts):
    rows, test_preds = [], {}
    for v in VERSIONS:
        cfg = CONFIGS[v]
        model = fit_eu_model(cfg, train)
        for split, part in parts.items():
            for scen, keep in [("full form", True), ("minimal form", False)]:
                p = _predict(model, cfg, part, keep)
                rows.append({"version": v, "split": split, "scenario": scen, **price_metrics(part["price"], p)})
                if split == "test" and scen == "full form":
                    test_preds[v] = p
        print(f"  {v}: " + "  ".join(f"{r['split']}/{r['scenario'][:4]} {r['mae']:,.0f}"
                                     for r in rows if r["version"] == v))
    for split, part in parts.items():
        p = _naive_baseline(train, part)
        rows.append({"version": "naive median", "split": split, "scenario": "make/model/year",
                     **price_metrics(part["price"], p)})
        if split == "test":
            test_preds["naive median"] = p
    return pd.DataFrame(rows), test_preds


def breakdowns(test, train, test_preds):
    counts = train["model_family"].value_counts()
    t = test.assign(rare=np.where(test["model_family"].map(counts).fillna(0) < RARE_THRESHOLD,
                                  "rare model (<200 train rows)", "common model"))
    top_brands = test["manufacturer"].value_counts().head(7).index
    t["brand"] = np.where(t["manufacturer"].isin(top_brands), t["manufacturer"], "other brands")
    out = {}
    for by in ["brand", "age_band", "price_band", "rare"]:
        rows = []
        for key, g in t.groupby(by, observed=True):
            idx = t.index.get_indexer(g.index)
            row = {by: key, "n": len(g)}
            for v, p in test_preds.items():
                row[f"{v} MdAPE"] = price_metrics(g["price"], p[idx])["mdape"]
            rows.append(row)
        out[by] = pd.DataFrame(rows).sort_values("n", ascending=False)
    return out


def unseen_model_test(df):
    """Leave-one-line-out on a fixed, spread-out sample of mid-sized model lines."""
    sizes = df.groupby(["manufacturer", "model_line"]).size()
    mid = sizes[(sizes >= 100) & (sizes <= 2000)].sort_values()
    step = max(len(mid) // LOLO_LINES, 1)
    sample = list(mid.index[::step][:LOLO_LINES])
    pool = df[df["split"] == "train"]
    rows = []
    for mk, line in sample:
        held = df[(df["manufacturer"] == mk) & (df["model_line"] == line)]
        tr = pool[~((pool["manufacturer"] == mk) & (pool["model_line"] == line))]
        row = {"make": mk, "model_line": line, "n": len(held)}
        for v in LOLO_VERSIONS:
            cfg = CONFIGS[v]
            m = price_metrics(held["price"], _predict(fit_eu_model(cfg, tr), cfg, held, True))
            row[f"{v} MdAPE"], row[f"{v} within10"] = m["mdape"], m["within_10"]
        rows.append(row)
        print(f"    {mk} {line} (n={len(held)}): " +
              "  ".join(f"{v} {row[f'{v} MdAPE']:.1f}%" for v in LOLO_VERSIONS))
    return pd.DataFrame(rows)


def run():
    t0 = time.time()
    df = add_segments(load_eu_enriched())
    df["split"] = assign_split(df["id"])
    train = df[df["split"] == "train"]
    parts = {s: df[df["split"] == s] for s in ["val", "test"]}

    print("[eval-all] versions side by side")
    res, test_preds = versions_side_by_side(df, train, parts)
    print("[eval-all] breakdowns on test")
    bd = breakdowns(parts["test"], train, test_preds)
    print("[eval-all] unseen-model test (leave one model line out)")
    lolo = unseen_model_test(df)

    REPORTS_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().isoformat(timespec="seconds")
    (REPORTS_DIR / "full_evaluation.json").write_text(json.dumps({
        "generated": stamp, "versions": res.to_dict(orient="records"),
        "breakdowns_test": {k: v.to_dict(orient="records") for k, v in bd.items()},
        "unseen_model": lolo.to_dict(orient="records")}, indent=2, default=str), encoding="utf-8")

    cols = ["version", "split", "scenario", "n", "mae", "rmse", "r2", "mape", "mdape", "within_10", "within_20"]
    md = [f"# Full evaluation ({stamp})", "",
          "Every version fit on **train** only; scored on val and test. eu_v1 is scored the way the app served it",
          "(form fields only). Minimal form = make/model (+ variant)/year/km.", "",
          "## Versions side by side", "", _fmt_table(res[cols]), "",
          "## Test breakdowns (full form, MdAPE %)", ""]
    for by, t in bd.items():
        md += [f"### {by}", "", _fmt_table(t), ""]
    md += ["## Unseen-model test", "",
           f"{len(lolo)} model lines (100-2,000 listings, spread across sizes). Each is removed from training,",
           "then all its listings are priced. Median over lines:", "",
           "| version | median MdAPE | median within ±10% |", "|---|---|---|"]
    for v in LOLO_VERSIONS:
        md.append(f"| {v} | {lolo[f'{v} MdAPE'].median():.1f}% | {lolo[f'{v} within10'].median():.1f}% |")
    md += ["", _fmt_table(lolo), ""]
    (REPORTS_DIR / "full_evaluation.md").write_text("\n".join(md), encoding="utf-8")
    print(f"[eval-all] wrote reports/full_evaluation.{{md,json}} ({time.time() - t0:.0f}s)")
    return res, bd, lolo


if __name__ == "__main__":
    run()
