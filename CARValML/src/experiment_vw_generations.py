"""
Do the VW-group / Opel generations (and registration months) help?

    python -m src.experiment_vw_generations   (~6 min on GPU)
        -> reports/vw_generations_experiment.{md,json}

Compares, on the same validation cars:
  before  eu_v6 fit on train with the old generation table (cached predictions
          from src.diagnose_german, data/processed/eu_v6_val_predictions.pkl)
  after   eu_v6 fit on train with the new table: VW, Skoda, Seat, Opel
          generations + launch months, and each listing's registration month
Breakdowns: all cars, the four brands, and changeover-year cars (a year in which
the line switched generation, so the year alone can't tell which one it is).
"""
import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from .config import CONFIGS
from .data_sources import load_training_frame
from .diagnose_german import CACHE
from .evaluation import assign_split, mask_to_form, price_metrics
from .generations import load_generations
from .train_eu import fit_eu_model, predict_point

REPORTS = Path(__file__).resolve().parents[1] / "reports"
NEW = ["Volkswagen", "Skoda", "Seat", "Opel"]


def changeover_years() -> set:
    """(make, line, year) where one generation ends and the next starts."""
    g = load_generations()
    out = set()
    for (mk, line), s in g.groupby(["make", "model_line"]):
        for r in s.itertuples():
            prev = s[(s["gen_start"] < r.gen_start) & (s["gen_end"].fillna(2100) >= r.gen_start)]
            if len(prev):
                out.add((mk, line, int(r.gen_start)))
    return out


def main():
    before = pd.read_pickle(CACHE).set_index("id")
    cfg = CONFIGS["eu_v6"]
    cols = cfg.numeric_features + cfg.categorical_features
    df = load_training_frame(cfg.sources)
    df["split"] = assign_split(df["id"])
    train, val = df[df["split"] == "train"], df[df["split"] == "val"].set_index("id")
    print(f"fitting eu_v6 on train with the new generations ({len(train):,} rows) ...", flush=True)
    model = fit_eu_model(cfg, train)
    val = val.loc[before.index]
    after = {"full form": predict_point(model, mask_to_form(val[cols], True)),
             "minimal form": predict_point(model, mask_to_form(val[cols], False))}
    prior = {"full form": before["pred_full"].to_numpy(), "minimal form": before["pred_min"].to_numpy()}

    co = changeover_years()
    is_co = np.array([(m, l, int(y)) in co for m, l, y in zip(val["manufacturer"], val["model_line"], val["year"])])
    new = val["manufacturer"].isin(NEW).to_numpy()
    slices = [("all cars", np.ones(len(val), bool)), ("VW / Skoda / Seat / Opel", new),
              ("  of which changeover years", new & is_co), ("other brands", ~new),
              ("changeover years, all brands", is_co)]
    y = val["price"].to_numpy()
    rows = []
    for scen in after:
        for name, m in slices:
            b, a = price_metrics(y[m], prior[scen][m]), price_metrics(y[m], after[scen][m])
            rows.append({"form": scen, "cars": name, "n": int(m.sum()), "MAE before": b["mae"], "MAE after": a["mae"],
                         "MdAPE before": b["mdape"], "MdAPE after": a["mdape"]})
    res = pd.DataFrame(rows)

    stamp = datetime.now().isoformat(timespec="seconds")
    md = [f"# VW-group + Opel generations: do they help?\n\n_generated {stamp} by `python -m src.experiment_vw_generations`; "
          "eu_v6 fit on train, scored on val; before = old generation table, after = + VW/Skoda/Seat/Opel generations "
          "and registration months_\n",
          "Changeover years = a year in which the model line switched generation (e.g. a 2010 Passat: B6 or B7).\n"]
    for scen, g in res.groupby("form", sort=False):
        md += [f"## {scen}\n", "| cars | n | MAE before | MAE after | change | MdAPE before | MdAPE after |",
               "|---|---|---|---|---|---|---|"]
        for r in g.itertuples():
            md.append(f"| {r.cars} | {r.n:,} | EUR {r._4:,.0f} | EUR {r._5:,.0f} | {(r._5 / r._4 - 1) * 100:+.1f}% "
                      f"| {r._6:.2f}% | {r._7:.2f}% |")
        md.append("")
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "vw_generations_experiment.md").write_text("\n".join(md), encoding="utf-8")
    (REPORTS / "vw_generations_experiment.json").write_text(json.dumps({"generated": stamp, "rows": rows}, indent=2),
                                                            encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
