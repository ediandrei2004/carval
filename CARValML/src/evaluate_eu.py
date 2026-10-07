"""
Baseline evaluation of the EU price model under the shared protocol.

Answers "where are we?" before any tuning:
  1. current model (eu_v1 config), scored on fully known listings
  2. the same model as the app actually serves it (form fields only)
  3. a "form-only" model trained on just the features the form provides
  4. a naive baseline (median price of the same model family + year)

Trains on the train split only; reports val and test. Writes
reports/baseline_eval.json and reports/baseline_eval.md. Does NOT touch
models/model_eu_v1.pkl or the registry.

Usage:
    python -m src.evaluate_eu
"""
from dataclasses import replace
from datetime import datetime
from pathlib import Path
import json
import time

import numpy as np
import pandas as pd

from .config import EU_CONFIG, FORM_FEATURES
from .data_loading_eu import load_eu_data
from .evaluation import (
    assign_split, price_metrics, add_segments, segment_table, mask_to_form,
)
from .train_eu import _build_eu_model

REPORTS_DIR = Path("reports")
METRIC_COLS = ["n", "mae", "rmse", "r2", "mape", "mdape", "within_10", "within_20"]


def _naive_baseline(train: pd.DataFrame, target: pd.DataFrame) -> np.ndarray:
    """Median train price for (model_family, year) → model_family → global."""
    by_fy = train.groupby(["model_family", "year"])["price"].median()
    by_f = train.groupby("model_family")["price"].median()
    glob = train["price"].median()
    keys = list(zip(target["model_family"], target["year"]))
    pred = pd.Series(by_fy.reindex(keys).to_numpy(), index=target.index)
    pred = pred.fillna(target["model_family"].map(by_f)).fillna(glob)
    return pred.to_numpy()


def _fmt_table(df: pd.DataFrame) -> str:
    """Minimal markdown table (avoids a tabulate dependency)."""
    def fmt(v):
        if isinstance(v, float):
            return f"{v:,.3f}" if abs(v) < 2 else f"{v:,.1f}"
        return str(v)
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(fmt(r[c]) for c in cols) + " |")
    return "\n".join(lines)


def evaluate():
    t0 = time.time()
    cfg_full = EU_CONFIG
    form_num = [c for c in cfg_full.numeric_features if c in FORM_FEATURES]
    form_cat = [c for c in cfg_full.categorical_features if c in FORM_FEATURES]
    cfg_form = replace(cfg_full, numeric_features=form_num,
                       categorical_features=form_cat, version_tag="eu_form_only")

    print("[eval] loading data ...")
    df = add_segments(load_eu_data())
    df["split"] = assign_split(df["id"])
    sizes = df["split"].value_counts().to_dict()
    print(f"[eval] {len(df):,} rows  split sizes: {sizes}")

    train = df[df["split"] == "train"]
    parts = {s: df[df["split"] == s] for s in ["val", "test"]}

    feats_full = cfg_full.numeric_features + cfg_full.categorical_features
    feats_form = cfg_form.numeric_features + cfg_form.categorical_features

    print("[eval] training current model (all features) ...")
    m_full = _build_eu_model(cfg_full).fit(train[feats_full], train["price"])
    print("[eval] training form-only model ...")
    m_form = _build_eu_model(cfg_form).fit(train[feats_form], train["price"])

    results, preds = [], {}
    for split, part in parts.items():
        X = part[feats_full]
        scenarios = {
            ("current model", "all listing data"): m_full.predict(X),
            ("current model", "form: all fields"): m_full.predict(mask_to_form(X, True)),
            ("current model", "form: make/model/year/km only"): m_full.predict(mask_to_form(X, False)),
            ("form-only model", "form: all fields"): m_form.predict(mask_to_form(X, True)[feats_form]),
            ("form-only model", "form: make/model/year/km only"): m_form.predict(mask_to_form(X, False)[feats_form]),
            ("naive median", "make/model/year"): _naive_baseline(train, part),
        }
        for (model, inputs), p in scenarios.items():
            results.append({"split": split, "model": model, "inputs": inputs,
                            **price_metrics(part["price"], p)})
            preds[(split, model, inputs)] = p

    res = pd.DataFrame(results)
    pd.set_option("display.width", 200)
    print("\n" + res[["split", "model", "inputs"] + METRIC_COLS].round(3).to_string(index=False))

    # segment breakdown: the app's real situation (current model, full form) on test
    test = parts["test"]
    p_served = preds[("test", "current model", "form: all fields")]
    p_ideal = preds[("test", "current model", "all listing data")]
    segments = {}
    for by in ["price_band", "manufacturer", "age_band", "generation_known"]:
        seg = segment_table(test, p_served, by)
        ideal = segment_table(test, p_ideal, by)[[by, "mape"]].rename(columns={"mape": "mape_all_data"})
        segments[by] = seg.merge(ideal, on=by, how="left")

    REPORTS_DIR.mkdir(exist_ok=True)
    payload = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "rows": int(len(df)),
        "split_sizes": {k: int(v) for k, v in sizes.items()},
        "results": results,
        "segments_test_served": {k: v.to_dict(orient="records") for k, v in segments.items()},
    }
    (REPORTS_DIR / "baseline_eval.json").write_text(
        json.dumps(payload, indent=2, default=str), encoding="utf-8")

    md = [f"# Baseline evaluation ({payload['generated']})", "",
          f"{len(df):,} listings, split {sizes}. Models trained on train only.", "",
          "## Overall", "",
          _fmt_table(res[["split", "model", "inputs"] + METRIC_COLS]), "",
          "## Test segments: current model as served (form, all fields)", "",
          "`mape_all_data` = same segment when the model sees the full listing.", ""]
    for by, seg in segments.items():
        md += [f"### {by}", "", _fmt_table(seg[[by] + METRIC_COLS + ["mape_all_data"]]), ""]
    (REPORTS_DIR / "baseline_eval.md").write_text("\n".join(md), encoding="utf-8")

    print(f"\n[eval] wrote reports/baseline_eval.{{json,md}}  ({time.time() - t0:.0f}s)")
    return res, segments


if __name__ == "__main__":
    evaluate()
