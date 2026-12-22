"""
Does bringing NL / AT / FR listings to German level help? (2026-12-22, src/country_index.py)

Two fits on train with eu_v9's settings: eu_v9 as is, and eu_v9 with the country index. Both
scored on the val cars the two frames share (the index runs before the outlier cleaning, so a
few rows differ), against the same target: the year-indexed price at the listing's own country
level. The indexed model predicts German level, so its predictions for NL / AT / FR cars are
multiplied back by their factor before scoring. The headline is the German cars: the site
quotes German prices, so that is where the app's accuracy lives.

    .venv\\Scripts\\python.exe -m src.experiment_country
→ reports/country_experiment.md (+ data/processed/eu_v10_country_index.csv, the factors)
"""
from dataclasses import replace
from pathlib import Path
import json
import time

import numpy as np
import pandas as pd

from . import evaluation as E
from .config import EU_V9_CONFIG
from .country_index import _country
from .data_sources import PROCESSED_DIR, load_frame
from .train_eu import fit_eu_model, predict_point

REPORT = Path("reports/country_experiment.md")


def main():
    t0 = time.time()
    base = replace(EU_V9_CONFIG, model_params={**EU_V9_CONFIG.model_params, "n_jobs": 4})
    idx = replace(base, country_index=True, version_tag="eu_v10_country")
    a = load_frame(base, log_dir=None)
    b = load_frame(idx, log_dir=None)
    # the factor table, for the thesis
    pd.DataFrame(b.attrs["country_index"]["factors"]).to_csv(PROCESSED_DIR / "eu_v10_country_index.csv",
                                                             index=False, encoding="utf-8-sig")
    key = lambda f: f["source"].astype(str) + "|" + f["id"].astype(str)
    a["key"], b["key"] = key(a), key(b)
    va, vb = a[a["split"] == "val"].set_index("key"), b[b["split"] == "val"].set_index("key")
    common = va.index.intersection(vb.index)
    va, vb = va.loc[common], vb.loc[common]
    y = va["price"].to_numpy()                       # country level (year-indexed for Germany 2023)
    cc = _country(va.reset_index()).to_numpy()
    print(f"val cars in both frames: {len(common):,} (of {len(a[a.split == 'val']):,} / {len(b[b.split == 'val']):,})")

    feats = base.numeric_features + base.categorical_features
    preds = {}
    for name, cfg, frame, val in (("eu_v9", base, a, va), ("+ country index", idx, b, vb)):
        t = time.time()
        model = fit_eu_model(cfg, frame[frame["split"] == "train"])
        back = val["country_factor"].to_numpy() if "country_factor" in val.columns else 1.0
        preds[name] = {scen: predict_point(model, E.mask_to_form(val[feats], keep)) * back
                       for scen, keep in (("full form", True), ("minimal form", False))}
        print(f"  {name} fitted ({time.time() - t:.0f}s)")

    groups = {"all": np.ones(len(y), bool), "German cars (what the site quotes)": cc == "DE",
              "NL + AT + FR": np.isin(cc, ["NL", "AT", "FR"]), "IT + ES + BE + LU": np.isin(cc, ["IT", "ES", "BE", "LU"])}
    groups.update({f"country {c}": cc == c for c in ["NL", "AT", "FR", "IT", "ES", "BE"]})
    res = {}
    lines = ["# Country index: NL / AT / FR brought to German level (val, 2026-12-22)", "",
             "eu_v9's settings, fit on train, scored on the val cars both frames share, at each listing's own "
             "country price level (the indexed model's NL / AT / FR predictions multiplied back by their factor). "
             "Factors: `data/processed/eu_v10_country_index.csv`; method: `src/country_index.py`.", ""]
    for scen in ("full form", "minimal form"):
        lines += [f"## {scen}", "", "| cars | n | MAE eu_v9 | MAE + index | change | MdAPE eu_v9 | MdAPE + index | median bias eu_v9 | median bias + index |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for g, m in groups.items():
            if m.sum() < 30:
                continue
            x = E.price_metrics(y[m], preds["eu_v9"][scen][m])
            z = E.price_metrics(y[m], preds["+ country index"][scen][m])
            bx = (np.median(preds["eu_v9"][scen][m] / y[m]) - 1) * 100
            bz = (np.median(preds["+ country index"][scen][m] / y[m]) - 1) * 100
            res[f"{scen}|{g}"] = {"eu_v9": x, "index": z, "bias_eu_v9": bx, "bias_index": bz}
            lines.append(f"| {g} | {x['n']:,} | {x['mae']:,.0f} | {z['mae']:,.0f} | {(z['mae'] / x['mae'] - 1) * 100:+.1f}% | "
                         f"{x['mdape']:.2f}% | {z['mdape']:.2f}% | {bx:+.1f}% | {bz:+.1f}% |")
        lines.append("")
    lines.append(f"Run time {(time.time() - t0) / 60:.0f} min. Script: `src/experiment_country.py`.")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (PROCESSED_DIR / "country_experiment.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"Done in {(time.time() - t0) / 60:.1f} min -> {REPORT}")


if __name__ == "__main__":
    main()
