"""
eu_v5 (AutoScout24 2025 only) vs eu_v6 (+ Germany 2023) on the same test cars.

    python -m src.compare_eu_v6     (~2 min) -> reports/eu_v6_comparison.{md,json}

Both models are fed the way the API feeds them: eu_v5 with its own frame (age
from the calendar year it was trained in, listing names as before), eu_v6 with
the multi-source frame (age at the listing date, catalog line names,
listing_year). The rows are matched by listing id, so the AutoScout24 test cars
are exactly the ones every earlier version was scored on. The Germany 2023 test
cars are scored for eu_v6 only (eu_v5 never priced a 2023 market).
"""
import json
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from . import ranges as R
from .config import CONFIGS
from .data_loading_eu import load_eu_enriched
from .data_sources import load_training_frame
from .evaluation import assign_split, mask_to_form, price_metrics, AGE_BANDS, AGE_BAND_LABELS, PRICE_BANDS, PRICE_BAND_LABELS
from .train_eu import _buckets, predict_point

MODELS = Path(__file__).resolve().parents[1] / "models"
REPORTS = Path(__file__).resolve().parents[1] / "reports"
PREMIUM = {"BMW", "Mercedes-Benz", "Audi", "Porsche"}
SCEN = {"full form": True, "minimal form": False}


def _load(tag):
    cfg = CONFIGS[tag]
    model = joblib.load(MODELS / f"model_{tag}.pkl")
    ranges = json.loads((MODELS / f"model_{tag}.ranges.json").read_text(encoding="utf-8"))
    return cfg, model, ranges


def _predict(cfg, model, ranges, part):
    """Point price + calibrated q10..q90 per scenario."""
    X = part[cfg.numeric_features + cfg.categorical_features]
    buckets = _buckets(ranges["support_table"], part)
    out = {}
    for scen, keep in SCEN.items():
        q = R.sort_quantiles(np.asarray(model.predict(mask_to_form(X, keep))))
        Q80 = np.array([ranges["calibration"][f"80|{scen}|{b}"] for b in buckets])
        Q50 = np.array([ranges["calibration"][f"50|{scen}|{b}"] for b in buckets])
        out[scen] = R.widen(q, Q80, Q50)
    return out


def _row(name, y, cal):
    m = price_metrics(y, cal[:, 2])
    c80 = R.band_coverage(cal, y, "80")
    return {"model": name, "n": m["n"], "MAE": m["mae"], "MdAPE": m["mdape"], "R2": m["r2"],
            "within 10%": m["within_10"], "80% band covers": c80["coverage"], "80% band width": c80["median_width_pct"]}


def _fmt(df: pd.DataFrame) -> str:
    d = df.copy()
    for c in d.columns:
        if c == "MAE":
            d[c] = d[c].map(lambda v: f"EUR {v:,.0f}")
        elif c == "n":
            d[c] = d[c].map(lambda v: f"{int(v):,}")
        elif c == "R2":
            d[c] = d[c].map(lambda v: f"{v:.3f}")
        elif d[c].dtype.kind == "f":
            d[c] = d[c].map(lambda v: f"{v:.1f}%")
    head = "| " + " | ".join(d.columns) + " |\n|" + "---|" * len(d.columns)
    return head + "\n" + "\n".join("| " + " | ".join(str(v) for v in r) + " |" for r in d.values)


def main():
    v5 = _load("eu_v5")
    v6 = _load("eu_v6")

    f5 = load_eu_enriched()
    f5 = f5[assign_split(f5["id"]) == "test"]
    f6 = load_training_frame(CONFIGS["eu_v6"].sources)
    f6 = f6[assign_split(f6["id"]) == "test"]
    a6 = f6[f6["source"] == "as24"].set_index("id")
    f5 = f5.set_index("id").loc[a6.index]                 # same cars, same order
    d6 = f6[f6["source"] == "de2023"]

    p5 = _predict(*v5, f5)
    p6 = _predict(*v6, a6)
    pd6 = _predict(*v6, d6)
    y = a6["price"].to_numpy()

    # groups for the breakdowns (identical for both models: same rows)
    as24_all = load_eu_enriched()
    thin = set(as24_all["manufacturer"].value_counts().loc[lambda s: s < 1000].index)
    group = np.where(a6["manufacturer"].isin(PREMIUM), "BMW / Mercedes / Audi / Porsche",
                     np.where(a6["manufacturer"].isin(thin), "brands with <1,000 listings before", "other brands"))
    breakdowns = {
        "brand group": group,
        "age at listing": pd.cut(a6["car_age"], AGE_BANDS, labels=AGE_BAND_LABELS).astype(str).to_numpy(),
        "price band": pd.cut(a6["price"], PRICE_BANDS, labels=PRICE_BAND_LABELS).astype(str).to_numpy(),
    }

    results, md = {}, []
    stamp = datetime.now().isoformat(timespec="seconds")
    md.append(f"# eu_v5 vs eu_v6\n\n_generated {stamp} by `python -m src.compare_eu_v6`_\n")
    md.append("eu_v5: AutoScout24 2025 only (107,951 listings). eu_v6: + Germany 2023 "
              f"({int(v6[2]['n_rows']):,} listings in total), age at the listing date, `listing_year`. "
              "Prices are the calibrated median; bands are the conformal 80% bands.\n")

    for scen in SCEN:
        tab = pd.DataFrame([_row("eu_v5", y, p5[scen]), _row("eu_v6", y, p6[scen])])
        results[f"as24 test|{scen}"] = tab.to_dict("records")
        md += [f"## AutoScout24 test cars, {scen}\n", _fmt(tab), ""]
        if scen == "full form":
            for name, g in breakdowns.items():
                rows = []
                for key in pd.unique(g):
                    m = g == key
                    if m.sum() < 50:
                        continue
                    r5, r6 = _row("eu_v5", y[m], p5[scen][m]), _row("eu_v6", y[m], p6[scen][m])
                    rows.append({name: key, "n": int(m.sum()), "MAE v5": r5["MAE"], "MAE v6": r6["MAE"],
                                 "change": (r6["MAE"] / r5["MAE"] - 1) * 100,
                                 "MdAPE v5": r5["MdAPE"], "MdAPE v6": r6["MdAPE"]})
                t = pd.DataFrame(rows).sort_values("n", ascending=False)
                t["MAE v6"] = t["MAE v6"].map(lambda v: f"EUR {v:,.0f}")
                t["MAE v5"] = t["MAE v5"].map(lambda v: f"EUR {v:,.0f}")
                results[f"breakdown|{name}"] = t.to_dict("records")
                md += [f"### by {name} (full form)\n", _fmt(t), ""]

    yd = d6["price"].to_numpy()
    new = ~d6["manufacturer"].isin(set(as24_all["manufacturer"]))
    md.append("## Germany 2023 test cars (eu_v6 only)\n")
    for scen in SCEN:
        rows = [_row(f"all ({scen})", yd, pd6[scen]),
                _row(f"brands absent from AutoScout24 2025 ({scen})", yd[new.to_numpy()], pd6[scen][new.to_numpy()])]
        tab = pd.DataFrame(rows)
        results[f"de2023 test|{scen}"] = tab.to_dict("records")
        md += [_fmt(tab), ""]

    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "eu_v6_comparison.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (REPORTS / "eu_v6_comparison.json").write_text(json.dumps({"generated": stamp, **results}, indent=2, default=str),
                                                   encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
