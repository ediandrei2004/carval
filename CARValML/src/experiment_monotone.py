"""
Does "the price never rises with more km" cost accuracy?

    python -m src.experiment_monotone     (~11 min on GPU)
        -> reports/monotone_experiment.{md,json}

Two fits on train, scored on val: eu_v7 without and with monotone constraints on
mileage and km_per_year. Besides accuracy, a curve check: 500 validation cars are
re-priced at 0 to 300k km (10k steps), counting curves where the price goes UP
somewhere by more than 0.5%. Plus the case that started it: a 2012 Audi RS 5.
"""
import json
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from .config import CONFIGS
from .data_sources import load_training_frame
from .evaluation import assign_split, mask_to_form, price_metrics
from .train_eu import fit_eu_model, predict_point

REPORTS = Path(__file__).resolve().parents[1] / "reports"
SWEEP = np.arange(0, 300_001, 10_000)


def curves(model, cfg, rows: pd.DataFrame) -> np.ndarray:
    """Price of each row at every SWEEP mileage, shape (rows, steps)."""
    cols = cfg.numeric_features + cfg.categorical_features
    rep = rows.loc[rows.index.repeat(len(SWEEP))].copy()
    rep["mileage"] = np.tile(SWEEP, len(rows))
    rep["km_per_year"] = rep["mileage"] / rep["car_age"].replace(0, 1)
    return predict_point(model, rep[cols]).reshape(len(rows), len(SWEEP))


def main():
    cfg_on = CONFIGS["eu_v7"]
    cfg_off = replace(cfg_on, monotone=None)
    cols = cfg_on.numeric_features + cfg_on.categorical_features
    df = load_training_frame(cfg_on.sources)
    df["split"] = assign_split(df["id"])
    train, val = df[df["split"] == "train"], df[df["split"] == "val"]
    sample = val.sample(500, random_state=7)
    rs5 = df[(df["manufacturer"] == "Audi") & (df["model_line"] == "A5") & (df["variant_tier"] == 2)
             & (df["year"] == 2012)].head(1)

    rows, curve_stats, rs5_curves = [], {}, {}
    for name, cfg in [("without rule", cfg_off), ("with rule", cfg_on)]:
        print(f"fitting {name} ...", flush=True)
        model = fit_eu_model(cfg, train)
        for scen, keep in [("full form", True), ("minimal form", False)]:
            pred = predict_point(model, mask_to_form(val[cols], keep))
            for src, m in [("all", np.ones(len(val), bool))] + [(s, (val["source"] == s).to_numpy())
                                                               for s in sorted(val["source"].unique())]:
                met = price_metrics(val["price"].to_numpy()[m], pred[m])
                rows.append({"model": name, "form": scen, "cars": src, "n": met["n"], "MAE": met["mae"],
                             "MdAPE": met["mdape"]})
        c = curves(model, cfg, sample)
        rise = c[:, 1:] / c[:, :-1] - 1
        curve_stats[name] = {"curves going up > 0.5% somewhere": int((rise > 0.005).any(axis=1).sum()),
                             "of": len(sample), "largest single rise %": float(rise.max() * 100)}
        if len(rs5):
            rs5_curves[name] = {int(k): float(v) for k, v in zip(SWEEP[::5], curves(model, cfg, rs5)[0][::5])}

    res = pd.DataFrame(rows)
    stamp = datetime.now().isoformat(timespec="seconds")
    md = [f"# Mileage rule: does it cost accuracy?\n\n_generated {stamp} by `python -m src.experiment_monotone`; "
          "eu_v7 settings fit on train, scored on val_\n", "## Accuracy\n",
          "| model | form | cars | n | MAE | MdAPE |", "|---|---|---|---|---|---|"]
    md += [f"| {r.model} | {r.form} | {r.cars} | {r.n:,} | EUR {r.MAE:,.0f} | {r.MdAPE:.2f}% |" for r in res.itertuples()]
    md += ["", "## Price curves (500 validation cars, 0-300k km)\n", "| model | curves going up > 0.5% | largest single rise |",
           "|---|---|---|"]
    md += [f"| {k} | {v['curves going up > 0.5% somewhere']} of {v['of']} | {v['largest single rise %']:.1f}% |"
           for k, v in curve_stats.items()]
    if rs5_curves:
        r = rs5.iloc[0]
        md += ["", f"## 2012 Audi RS 5 ({int(r['engine_hp']) if r['engine_hp'] == r['engine_hp'] else '?'} hp)\n",
               "| km | " + " | ".join(f"{k // 1000}k" for k in next(iter(rs5_curves.values()))) + " |",
               "|---|" + "---|" * len(next(iter(rs5_curves.values())))]
        md += [f"| {k} | " + " | ".join(f"EUR {v:,.0f}" for v in c.values()) + " |" for k, c in rs5_curves.items()]
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "monotone_experiment.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (REPORTS / "monotone_experiment.json").write_text(json.dumps(
        {"generated": stamp, "rows": rows, "curves": curve_stats, "rs5": rs5_curves}, indent=2), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
