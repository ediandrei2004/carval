"""
Does a second dataset help? (eu_v6 lost to eu_v5 on the AutoScout24 test cars.)

    python -m src.experiment_sources     (~25 min on GPU) -> reports/sources_experiment.{md,json}

All variants are fit on train and scored on VAL (tuning decisions use val only),
per dataset, full form and minimal form. Point price = the median quantile.

  A  AutoScout24 only, new pipeline (age at listing date, catalog line names)
  B  both datasets, eu_v6 settings
  C  both datasets, bigger model (more and deeper trees)
  D  both datasets, Germany 2023 rows weighted 0.5
  E  AutoScout24 only, bigger model (control for C)
  F  both datasets, biggest model
"""
import json
import time
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from .config import CONFIGS
from .data_sources import load_training_frame
from .evaluation import assign_split, field_dropout, mask_to_form, price_metrics
from .train_eu import _build_eu_model, predict_point

REPORTS = Path(__file__).resolve().parents[1] / "reports"


def fit(cfg, frame, weights=None):
    if cfg.field_dropout:
        frame = field_dropout(frame.assign(_w=weights if weights is not None else 1.0),
                              cfg.field_dropout, seed=cfg.random_state)
    cols = cfg.numeric_features + cfg.categorical_features
    kw = {"regressor__sample_weight": frame["_w"].to_numpy()} if weights is not None else {}
    return _build_eu_model(cfg).fit(frame[cols], frame["price"], **kw)


def main():
    base = CONFIGS["eu_v6"]
    df = load_training_frame(base.sources)
    df["split"] = assign_split(df["id"])
    train, val = df[df["split"] == "train"], df[df["split"] == "val"]
    cols = base.numeric_features + base.categorical_features

    bigger = replace(base, model_params={**base.model_params, "n_estimators": 1500, "max_depth": 10})
    biggest = replace(base, model_params={**base.model_params, "n_estimators": 3000, "max_depth": 10})
    variants = [
        ("A  AutoScout24 only", base, train[train["source"] == "as24"], None),
        ("B  both, eu_v6 settings", base, train, None),
        ("C  both, bigger model (1500 trees, depth 10)", bigger, train, None),
        ("D  both, German rows weight 0.5", base, train, np.where(train["source"] == "de2023", 0.5, 1.0)),
        # control: is C's gain the bigger model alone, or the second dataset?
        ("E  AutoScout24 only, bigger model", bigger, train[train["source"] == "as24"], None),
        ("F  both, biggest model (3000 trees, depth 10)", biggest, train, None),
    ]
    rows = []
    for name, cfg, tr, w in variants:
        t = time.time()
        model = fit(cfg, tr, w)
        secs = time.time() - t
        for src, part in val.groupby("source"):
            for scen, keep in [("full form", True), ("minimal form", False)]:
                m = price_metrics(part["price"], predict_point(model, mask_to_form(part[cols], keep)))
                rows.append({"variant": name, "val set": src, "form": scen, "n": m["n"], "MAE": m["mae"],
                             "MdAPE": m["mdape"], "R2": m["r2"], "within 10%": m["within_10"], "fit s": secs})
        print(f"{name}: {secs:.0f}s  " + "  ".join(
            f"{r['val set']}/{r['form'][:4]} {r['MAE']:,.0f}" for r in rows if r["variant"] == name), flush=True)

    res = pd.DataFrame(rows)
    stamp = datetime.now().isoformat(timespec="seconds")
    md = [f"# Second dataset: does it help?\n\n_generated {stamp} by `python -m src.experiment_sources`; "
          "fit on train, scored on val_\n"]
    for (src, scen), g in res.groupby(["val set", "form"], sort=False):
        t = g[["variant", "n", "MAE", "MdAPE", "R2", "within 10%", "fit s"]].copy()
        t["MAE"] = t["MAE"].map(lambda v: f"EUR {v:,.0f}")
        for c in ["MdAPE", "within 10%"]:
            t[c] = t[c].map(lambda v: f"{v:.1f}%")
        t["R2"] = t["R2"].map(lambda v: f"{v:.3f}")
        t["fit s"] = t["fit s"].map(lambda v: f"{v:.0f}")
        t["n"] = t["n"].map(lambda v: f"{v:,}")
        md += [f"## val: {src}, {scen}\n", "| " + " | ".join(t.columns) + " |\n|" + "---|" * len(t.columns),
               *["| " + " | ".join(map(str, r)) + " |" for r in t.values], ""]
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "sources_experiment.md").write_text("\n".join(md), encoding="utf-8")
    (REPORTS / "sources_experiment.json").write_text(json.dumps({"generated": stamp, "rows": rows}, indent=2),
                                                     encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
