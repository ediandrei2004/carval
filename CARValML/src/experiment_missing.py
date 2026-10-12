"""
Step 2 experiment: how should the model handle form fields the user skips?

Variants (all on the eu_v2 form features, fit on train, scored on VAL only):
  - eu_v2 as is (blank → median / most-frequent value)
  - native missing (blank numeric → NaN for XGBoost, blank text → "unknown")
  - native missing + field dropout at p = 0.25 / 0.5 / 0.75 / 1.0

Selection rule, fixed before running: lowest val MAE on the minimal form
(make/model/year/km), provided full-form val MAE is at most 2% worse than eu_v2.

Usage:
    python -m src.experiment_missing     -> reports/step2_missing_values.{md,json}
"""
from dataclasses import replace
from datetime import datetime
from pathlib import Path
import json
import time

import pandas as pd

from .config import EU_V2_CONFIG
from .data_loading_eu import load_eu_data
from .evaluation import assign_split, price_metrics, mask_to_form
from .evaluate_eu import _naive_baseline, _fmt_table
from .train_eu import fit_eu_model

REPORTS_DIR = Path("reports")
DROPOUT_RATES = [0.25, 0.5, 0.75, 1.0]
MAX_FULL_FORM_REGRESSION = 0.02


def run():
    t0 = time.time()
    df = load_eu_data()
    df["split"] = assign_split(df["id"])
    train, val = df[df["split"] == "train"], df[df["split"] == "val"]

    variants = {"eu_v2 (median / most-frequent fill)": EU_V2_CONFIG,
                "native missing": replace(EU_V2_CONFIG, native_missing=True)}
    for p in DROPOUT_RATES:
        variants[f"native missing + dropout {p:.2f}"] = replace(
            EU_V2_CONFIG, native_missing=True, field_dropout=p)

    feats = EU_V2_CONFIG.numeric_features + EU_V2_CONFIG.categorical_features
    X_val = val[feats]
    rows = []
    for name, cfg in variants.items():
        t = time.time()
        model = fit_eu_model(cfg, train)
        for scenario, keep in [("full form", True), ("minimal form", False)]:
            m = price_metrics(val["price"], model.predict(mask_to_form(X_val, keep)))
            rows.append({"variant": name, "scenario": scenario, **m})
        print(f"  {name:<40} {time.time() - t:5.0f}s  "
              f"full MAE {rows[-2]['mae']:>7,.0f}  minimal MAE {rows[-1]['mae']:>7,.0f}")

    naive = price_metrics(val["price"], _naive_baseline(train, val))
    rows.append({"variant": "naive median (model family + year)", "scenario": "minimal form", **naive})
    res = pd.DataFrame(rows)

    # apply the pre-registered selection rule
    full = res[res.scenario == "full form"].set_index("variant")["mae"]
    minimal = res[res.scenario == "minimal form"].set_index("variant")["mae"]
    ref = full["eu_v2 (median / most-frequent fill)"]
    eligible = [v for v in full.index if full[v] <= ref * (1 + MAX_FULL_FORM_REGRESSION)]
    chosen = min(eligible, key=lambda v: minimal[v])
    print(f"\n  chosen: {chosen}  (full {full[chosen]:,.0f} vs ref {ref:,.0f}; "
          f"minimal {minimal[chosen]:,.0f}; naive {naive['mae']:,.0f})")

    REPORTS_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().isoformat(timespec="seconds")
    (REPORTS_DIR / "step2_missing_values.json").write_text(json.dumps(
        {"generated": stamp, "chosen": chosen, "results": rows}, indent=2), encoding="utf-8")
    cols = ["variant", "scenario", "n", "mae", "rmse", "r2", "mape", "mdape", "within_10", "within_20"]
    md = [f"# Step 2: handling skipped form fields ({stamp})", "",
          "All variants use the eu_v2 form features, fit on train, scored on **val**.",
          "Selection rule (fixed before running): lowest minimal-form MAE with full-form",
          f"MAE at most {MAX_FULL_FORM_REGRESSION:.0%} worse than eu_v2.", "",
          _fmt_table(res[cols]), "", f"**Chosen:** {chosen}", ""]
    (REPORTS_DIR / "step2_missing_values.md").write_text("\n".join(md), encoding="utf-8")
    print(f"  wrote reports/step2_missing_values.{{md,json}}  ({time.time() - t0:.0f}s)")
    return chosen, res


if __name__ == "__main__":
    run()
