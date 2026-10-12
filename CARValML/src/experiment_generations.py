"""
Generation experiment: old lookup features vs the new hand-drafted generations
(src/generations.py, data/reference/generations.csv).

All variants = eu_v3 + all taxonomy features, fit on train, scored on VAL:
  old generations   generation_id, model_gen      (data/processed/generation_lookup.json)
  new generations   gen_code, gen_index, gen_start, design_age, facelift
  both              old + new

Scenarios: full form, minimal form (identity = make, line, variant, year, km;
generation follows from line + year), and per brand (full form).

Usage:
    python -m src.experiment_generations   -> reports/generation_experiment.{md,json}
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
from .generations import assign_generations
from .taxonomy import apply_taxonomy
from .train_eu import fit_eu_model

REPORTS_DIR = Path("reports")
OLD_NUM, OLD_CAT = ["generation_id"], ["model_gen"]
NEW_NUM, NEW_CAT = ["gen_index", "gen_start", "design_age", "facelift"], ["gen_code"]
TAX_NUM, TAX_CAT = ["brand_tier", "variant_tier"], ["segment", "model_line"]
BRANDS = ["BMW", "Porsche", "Mercedes-Benz", "Audi", "Alfa Romeo"]

VARIANTS = {
    "old generations": (OLD_NUM, OLD_CAT),
    "new generations": (NEW_NUM, NEW_CAT),
    "both": (OLD_NUM + NEW_NUM, OLD_CAT + NEW_CAT),
}


def _mask(X, keep):
    out = X.copy()
    for c in out.columns:
        if c not in keep:
            out[c] = np.nan
    return out


def run():
    t0 = time.time()
    df = assign_generations(apply_taxonomy(load_eu_data()))
    df["split"] = assign_split(df["id"])
    train, val = df[df.split == "train"], df[df.split == "val"]
    base_num = [c for c in EU_V3_CONFIG.numeric_features if c != "generation_id"]
    base_cat = [c for c in EU_V3_CONFIG.categorical_features if c != "model_gen"]
    ident_base = [c for c in FORM_REQUIRED_FEATURES if c not in {"generation_id", "model_gen"}]

    rows = []
    for name, (gnum, gcat) in VARIANTS.items():
        num, cat = base_num + TAX_NUM + gnum, base_cat + TAX_CAT + gcat
        cfg = replace(EU_V3_CONFIG, numeric_features=num, categorical_features=cat)
        feats = num + cat
        model = fit_eu_model(cfg, train)
        X = val[feats]
        full = model.predict(X)
        minimal = model.predict(_mask(X, ident_base + TAX_NUM + TAX_CAT + gnum + gcat))
        rows.append({"variant": name, "scenario": "full form", **price_metrics(val.price, full)})
        rows.append({"variant": name, "scenario": "minimal form", **price_metrics(val.price, minimal)})
        for b in BRANDS:
            m = (val.manufacturer == b).to_numpy()
            rows.append({"variant": name, "scenario": f"{b} (full form)", **price_metrics(val.price[m], full[m])})
        r = {x["scenario"]: x for x in rows if x["variant"] == name}
        print(f"  {name:<16} full {r['full form']['mae']:>6,.0f}/{r['full form']['mdape']:.1f}%  "
              f"minimal {r['minimal form']['mae']:>6,.0f}/{r['minimal form']['mdape']:.1f}%  | " +
              "  ".join(f"{b.split('-')[0]} {r[f'{b} (full form)']['mdape']:.1f}%" for b in BRANDS))

    res = pd.DataFrame(rows)
    REPORTS_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().isoformat(timespec="seconds")
    (REPORTS_DIR / "generation_experiment.json").write_text(
        json.dumps({"generated": stamp, "results": rows}, indent=2), encoding="utf-8")
    cols = ["variant", "scenario", "n", "mae", "mape", "mdape", "within_10", "within_20"]
    md = [f"# Generation experiment ({stamp})", "",
          "eu_v3 + all taxonomy features + generation features, fit on train, scored on **val**.", ""]
    for scen in res.scenario.unique():
        md += [f"## {scen}", "", _fmt_table(res[res.scenario == scen][cols]), ""]
    (REPORTS_DIR / "generation_experiment.md").write_text("\n".join(md), encoding="utf-8")
    print(f"[generations] wrote reports/generation_experiment.{{md,json}} ({time.time() - t0:.0f}s)")
    return res


if __name__ == "__main__":
    run()
