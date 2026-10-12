"""
Taxonomy experiment: does knowing brand tier, segment, model line and variant
tier make the price model better? (src/taxonomy.py, data/reference/*.csv)

Variants on top of eu_v3, fit on train, scored on VAL:
  base        eu_v3 as is
  + class     brand_tier + segment          (what kind of car / badge)
  + variant   variant_tier                  (base / sport / performance / halo)
  + line      model_line                    (A5, S5, RS5 share one line)
  + all       everything above

Scenarios:
  full form       every form field known
  minimal form    make, model, year, km + the taxonomy (the car's identity:
                  picking "RS5" in the form gives line, variant and segment)
  rare models     full form, only cars whose model family has < 200 train rows

Usage:
    python -m src.experiment_taxonomy    -> reports/taxonomy_experiment.{md,json},
                                            reports/taxonomy_review.csv
"""
from dataclasses import replace
from datetime import datetime
from pathlib import Path
import json
import time

import numpy as np
import pandas as pd

from .config import EU_V3_CONFIG, FORM_REQUIRED_FEATURES
from .data_loading_eu import load_eu_data
from .evaluation import assign_split, price_metrics
from .evaluate_eu import _fmt_table
from .taxonomy import apply_taxonomy, write_review
from .train_eu import fit_eu_model

REPORTS_DIR = Path("reports")
RARE_THRESHOLD = 200

VARIANTS = {
    "base (eu_v3)": ([], []),
    "+ class (brand tier, segment)": (["brand_tier"], ["segment"]),
    "+ variant tier": (["variant_tier"], []),
    "+ model line": ([], ["model_line"]),
    "+ all taxonomy": (["brand_tier", "variant_tier"], ["segment", "model_line"]),
}


def _mask(X: pd.DataFrame, keep: list) -> pd.DataFrame:
    out = X.copy()
    for col in out.columns:
        if col not in keep:
            out[col] = np.nan
    return out


def run():
    t0 = time.time()
    df = apply_taxonomy(load_eu_data())
    df["split"] = assign_split(df["id"])
    REPORTS_DIR.mkdir(exist_ok=True)
    write_review(df, REPORTS_DIR / "taxonomy_review.csv")
    train, val = df[df.split == "train"], df[df.split == "val"]
    counts = train["model_family"].value_counts()
    rare = val["model_family"].map(counts).fillna(0) < RARE_THRESHOLD
    print(f"[taxonomy] val {len(val):,} rows, {rare.sum():,} from rare model families (<{RARE_THRESHOLD} train rows)")

    rows = []
    for name, (num, cat) in VARIANTS.items():
        cfg = replace(EU_V3_CONFIG,
                      numeric_features=EU_V3_CONFIG.numeric_features + num,
                      categorical_features=EU_V3_CONFIG.categorical_features + cat)
        feats = cfg.numeric_features + cfg.categorical_features
        model = fit_eu_model(cfg, train)
        X = val[feats]
        identity = FORM_REQUIRED_FEATURES + num + cat
        preds = {
            "full form": model.predict(X),
            "minimal form": model.predict(_mask(X, identity)),
        }
        for scen, p in preds.items():
            rows.append({"variant": name, "scenario": scen, **price_metrics(val["price"], p)})
        rows.append({"variant": name, "scenario": "rare models (full form)",
                     **price_metrics(val["price"][rare], preds["full form"][rare.to_numpy()])})
        r = rows[-3:]
        print(f"  {name:<32} full {r[0]['mae']:>6,.0f} / {r[0]['mdape']:.1f}%   "
              f"minimal {r[1]['mae']:>6,.0f} / {r[1]['mdape']:.1f}%   rare {r[2]['mae']:>6,.0f} / {r[2]['mdape']:.1f}%")

    res = pd.DataFrame(rows)
    REPORTS_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().isoformat(timespec="seconds")
    (REPORTS_DIR / "taxonomy_experiment.json").write_text(
        json.dumps({"generated": stamp, "results": rows}, indent=2), encoding="utf-8")
    cols = ["variant", "scenario", "n", "mae", "mape", "mdape", "within_10", "within_20"]
    md = [f"# Taxonomy experiment ({stamp})", "",
          "eu_v3 + taxonomy features, fit on train, scored on **val**.",
          "Minimal form = make/model/year/km + the taxonomy (the car's identity).",
          f"Rare models = model families with < {RARE_THRESHOLD} training rows.", ""]
    for scen in ["full form", "minimal form", "rare models (full form)"]:
        md += [f"## {scen}", "", _fmt_table(res[res.scenario == scen][cols]), ""]
    (REPORTS_DIR / "taxonomy_experiment.md").write_text("\n".join(md), encoding="utf-8")
    print(f"[taxonomy] wrote reports/taxonomy_experiment.{{md,json}} ({time.time() - t0:.0f}s)")
    return res


if __name__ == "__main__":
    run()
