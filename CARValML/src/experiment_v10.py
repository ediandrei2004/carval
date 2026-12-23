"""
Is eu_v10 ready to train? Every candidate change, repeated with several random seeds (2026-12-23).

The size and country tests of 2026-12-22 showed gains of 0.4-0.9% from ONE fit each, small enough
to be luck. Here each setup is fitted with several seeds (XGBoost's row / column sampling and the
field dropout both follow the seed), on train only, and all are scored on the same val cars:

    eu_v9        as live                      + size       catalog size and weight
    + country    NL / AT / FR to German level
    eu_v10       no listing_year + size + country + "over twice similar cars" rule + Opel drafts
    eu_v10 NL+AT the same without the French adjustment

Scoring: every val car of eu_v9's frame, at its own country's price level (predictions of an
indexed model times the car's country factor). The rows the new rule would drop stay in, so the
rule can't flatter itself; a second line leaves them out for every setup.

    python -m src.experiment_v10 <frames dir> fit <seed>      one seed, all setups
    python -m src.experiment_v10 <frames dir> report          -> reports/eu_v10_candidates.md
"""
from dataclasses import replace
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd

from . import evaluation as E
from .config import EU_V9_CONFIG, EU_V10_CONFIG
from .country_index import _country, _hp_band
from .generations import assign_generations, load_generations
from .price_index import FUEL_GROUP
from .size_features import SIZE_FEATURES, add_size
from .taxonomy import REF_DIR
from .train_eu import fit_eu_model, predict_point

SIZE_CFG = replace(EU_V9_CONFIG, numeric_features=EU_V9_CONFIG.numeric_features + SIZE_FEATURES)
SETUPS = {"eu_v9": (EU_V9_CONFIG, "base"), "+ size": (SIZE_CFG, "base"), "+ country": (EU_V9_CONFIG, "c3"),
          "eu_v10": (EU_V10_CONFIG, "v10"), "eu_v10 NL+AT": (EU_V10_CONFIG, "v10_nofr")}


def with_drafts(df: pd.DataFrame) -> pd.DataFrame:
    """The Opel generation drafts, only for this test: the user checks them before they count."""
    draft = pd.read_csv(REF_DIR / "generations_draft.csv")
    merged = Path(sys.argv[1]) / "gens_with_drafts.csv"
    pd.concat([pd.read_csv(REF_DIR / "generations.csv"), draft]).to_csv(merged, index=False)
    m = (df["manufacturer"] == "Opel") & df["model_line"].isin(draft["model_line"])
    cols = ["gen_code", "gen_index", "gen_start", "design_age", "facelift"]
    new = assign_generations(df[m], load_generations(merged))[cols]
    out = df.copy()
    for c in cols:
        out.loc[m, c] = new[c]
    return out


def country_factor(val: pd.DataFrame, factors: list) -> np.ndarray:
    t = pd.DataFrame(factors).set_index(["country", "fuel_group", "hp_band"])["factor"].to_dict()
    cc, fg, hb = _country(val), val["fuel_type"].map(FUEL_GROUP).fillna("petrol"), _hp_band(val["engine_hp"])
    return np.array([t.get((c, f, h), t.get((c, f, "*"), t.get((c, "*", "*"), 1.0))) for c, f, h in zip(cc, fg, hb)])


def fit(folder: Path, seed: int):
    frames = {k: pd.read_pickle(folder / f"{k}.pkl") for k in ("base", "c3", "v10", "v10_nofr")}
    val = add_size(frames["base"][frames["base"]["split"] == "val"].reset_index(drop=True))
    val_drafts = with_drafts(val)
    out = {}
    for name, (cfg, key) in SETUPS.items():
        t = time.time()
        frame = frames[key]
        tr = frame[frame["split"] == "train"]
        v = val
        if name == "+ size":
            tr = add_size(tr)
        if name.startswith("eu_v10"):
            tr, v = with_drafts(tr), val_drafts
        cfg = replace(cfg, random_state=seed,
                      model_params={**cfg.model_params, "n_jobs": 3, "random_state": seed})
        model = fit_eu_model(cfg, tr)
        feats = cfg.numeric_features + cfg.categorical_features
        back = country_factor(v, frames[key].attrs["country_index"]["factors"]) if key != "base" else 1.0
        for scen, keep in (("full form", True), ("minimal form", False)):
            out[f"{name}|{scen}"] = predict_point(model, E.mask_to_form(v[feats], keep)) * back
        # what the site shows: German level, priced in the 2025 market
        out[f"{name}|site"] = predict_point(model, E.mask_to_form(v.assign(listing_year=2025)[feats], True))
        print(f"seed {seed} {name}: {time.time() - t:.0f}s", flush=True)
    pd.DataFrame(out).to_pickle(folder / f"preds_{seed}.pkl")


def report(folder: Path):
    base = pd.read_pickle(folder / "base.pkl")
    val = base[base["split"] == "val"].reset_index(drop=True)
    kept = val["id"].isin(pd.read_pickle(folder / "v10.pkl")["id"]).to_numpy()
    y, cc = val["price"].to_numpy(), _country(val).to_numpy()
    files = sorted(folder.glob("preds_*.pkl"))
    P = [pd.read_pickle(f) for f in files]
    groups = {"all": kept | True, "all, without the rows the new rules drop": kept, "German cars": cc == "DE",
              "German cars, without those rows": (cc == "DE") & kept, "NL": cc == "NL", "AT": cc == "AT", "FR": cc == "FR",
              "IT + ES + BE": np.isin(cc, ["IT", "ES", "BE"]),
              "Opel Vectra / Antara / Agila / Signum": ((val["manufacturer"] == "Opel") & val["model_line"].isin(
                  ["Vectra", "Antara", "Agila", "Signum"])).to_numpy()}
    L = ["# eu_v10 candidates, repeated with different seeds (val, 2026-12-23)", "", __doc__.split("    python")[0].strip(), "",
         f"Seeds: {len(P)}. Cells: mean MAE in EUR, mean change against eu_v9 with the same seed, and [lowest, highest] change.", ""]
    for scen in ("full form", "minimal form"):
        L += [f"## {scen}", "", "| cars | n | " + " | ".join(SETUPS) + " |", "|---|---:|" + "---:|" * len(SETUPS)]
        for g, m in groups.items():
            mae = {s: np.array([np.abs(p[f"{s}|{scen}"].to_numpy()[m] - y[m]).mean() for p in P]) for s in SETUPS}
            cells = [f"{mae['eu_v9'].mean():,.0f}"]
            for s in list(SETUPS)[1:]:
                ch = (mae[s] / mae["eu_v9"] - 1) * 100
                cells.append(f"{mae[s].mean():,.0f} ({ch.mean():+.1f}% [{ch.min():+.1f}, {ch.max():+.1f}])")
            L.append(f"| {g} | {int(m.sum()):,} | " + " | ".join(cells) + " |")
        L.append("")
    L += ["## What the site would show, by brand", "",
          "Median (site price / asking price) - 1, full form, mean over seeds. Germany 2023 cars carry their 2025-level price; "
          "AutoScout24 cars are real 2025 asking prices (German ones only).", "",
          "| brand | n 2023 | eu_v9 | eu_v10 | n 2025 DE | eu_v9 | eu_v10 |", "|---|---:|---:|---:|---:|---:|---:|"]
    src = val["source"].to_numpy()
    for b in ["Ford", "Opel", "Renault", "Volvo", "Alfa Romeo", "Volkswagen", "Skoda", "Audi", "BMW", "Mercedes-Benz", "Porsche"]:
        cells = []
        for m in ((val["manufacturer"] == b).to_numpy() & (src == "de2023"),
                  (val["manufacturer"] == b).to_numpy() & (src == "as24") & (cc == "DE")):
            cells.append(f"{int(m.sum()):,}")
            for s in ("eu_v9", "eu_v10"):
                cells.append(f"{np.mean([np.median(p[f'{s}|site'].to_numpy()[m] / y[m]) - 1 for p in P]) * 100:+.1f}%"
                             if m.sum() >= 15 else "too few")
        L.append(f"| {b} | " + " | ".join(cells) + " |")
    Path("reports/eu_v10_candidates.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[L.index("## full form"):]))


if __name__ == "__main__":
    d = Path(sys.argv[1])
    fit(d, int(sys.argv[3])) if sys.argv[2] == "fit" else report(d)
