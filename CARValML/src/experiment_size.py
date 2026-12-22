"""
Does the model price cars better when it knows how big and heavy they are? (2026-12-22)

eu_v9 knows a car by its name (make, model line, version tier, segment, generation), so a
line it saw rarely is priced from few listings. This test adds what the catalog says about
the car's size, all of it known from the identity alone (make + line + version + year),
so the minimal form gets it too:

    length_mm, width_mm, height_mm, curb_weight_kg   median of the catalog engines of that
                                                     line (same version tier when there is
                                                     one) in the phase sold that year
    hp_per_ton                                       engine_hp / weight: blanked with the
                                                     engine, since it reveals the power

Fits on train with eu_v9's exact settings, scored on val (decisions are made on val): eu_v9
as is, + size, + new price (the UK entry price relative to a typical new car that year,
src/new_prices_uk.py), and both. Result 2026-12-22: size in (small gain, -3 to -7% on rare and
unseen lines); new price pinned (it made rare lines ~5% worse).
Breakdowns by segment (SUV or not) and by how many training
listings the car's line had (support bucket), where size should matter most.

    .venv\\Scripts\\python.exe -m src.experiment_size ["eu_v9 + new price" ...]   (default: eu_v9, + size)
→ reports/size_experiment.md + data/processed/size_experiment.json
"""
from dataclasses import replace
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import evaluation as E
from . import ranges as R
from .catalog_link import _line_key, load_catalog_engines
from .config import EU_V9_CONFIG
from .data_sources import load_frame
from .train_eu import fit_eu_model, predict_point

SIZE_COLS = ["length_mm", "width_mm", "height_mm", "curb_weight_kg"]
YEAR_GRACE = 1
REPORT = Path("reports/size_experiment.md")
RESULTS = Path("data/processed/size_experiment.json")


def size_table() -> dict:
    """(line key, year, tier) -> median size, from the catalog engines on sale that year."""
    eng = load_catalog_engines()
    eng["key"] = _line_key(eng["make"], eng["model_line"])
    eng["phase_end"] = eng["phase_end"].fillna(2100)
    return {k: g[["phase_start", "phase_end", "variant_tier"] + SIZE_COLS].to_numpy(float)
            for k, g in eng.groupby("key")}


def add_size(df: pd.DataFrame) -> pd.DataFrame:
    table = size_table()
    key = _line_key(df["manufacturer"], df["model_line"])
    combos = pd.DataFrame({"key": key, "year": df["year"], "tier": df["variant_tier"].fillna(0)})
    out = {}
    for k, y, t in combos.drop_duplicates().itertuples(index=False):
        arr = table.get(k)
        val = [np.nan] * len(SIZE_COLS)
        if arr is not None and y == y:
            for grace in (0, YEAR_GRACE):
                on = (arr[:, 0] - grace <= y) & (y <= arr[:, 1] + grace)
                if on.any():
                    same = on & (arr[:, 2] == t)
                    pick = arr[same if same.any() else on, 3:]
                    with np.errstate(all="ignore"):
                        val = list(np.nanmedian(pick, axis=0)) if np.isfinite(pick).any() else val
                    break
        out[(k, y, t)] = val
    vals = np.array([out[r] for r in combos.itertuples(index=False, name=None)], float)
    df = df.copy()
    for i, c in enumerate(SIZE_COLS):
        df[c] = vals[:, i]
    df["hp_per_ton"] = df["engine_hp"] / df["curb_weight_kg"] * 1000
    return df


def _metrics(part, pred) -> dict:
    return E.price_metrics(part["price"], pred)


def score(model, val, feats, buckets) -> dict:
    out = {}
    for scen, keep in (("full form", True), ("minimal form", False)):
        pred = predict_point(model, E.mask_to_form(val[feats], keep))
        res = {"all": _metrics(val, pred)}
        for src, m in val.groupby("source").groups.items():
            idx = val.index.get_indexer(m)
            res[f"source {src}"] = _metrics(val.iloc[idx], pred[idx])
        suv = val["segment"].astype(str).str.startswith("SUV").to_numpy()
        res["SUVs"] = _metrics(val[suv], pred[suv])
        res["not SUVs"] = _metrics(val[~suv], pred[~suv])
        for b in R.BUCKETS:
            m = buckets == b
            if m.sum() >= 30:
                res[f"support {b}"] = _metrics(val[m], pred[m])
        for seg, g in val.groupby(val["segment"].astype(str)):
            if len(g) >= 300:
                idx = val.index.get_indexer(g.index)
                res[f"segment {seg}"] = _metrics(g, pred[idx])
        out[scen] = res
    return out


NEW_PRICE_COLS = ["entry_rel"]
VARIANTS = {                     # name -> extra numeric features
    "eu_v9": [],
    "eu_v9 + size": SIZE_COLS + ["hp_per_ton"],
    "eu_v9 + new price": NEW_PRICE_COLS,
    "eu_v9 + size + new price": SIZE_COLS + ["hp_per_ton"] + NEW_PRICE_COLS,
}


def add_new_price(df: pd.DataFrame) -> pd.DataFrame:
    """UK entry price relative to a typical new car that year (src/new_prices_uk.py)."""
    p = pd.read_csv(Path("data/reference/new_prices_uk.csv"), usecols=["make", "model_line", "year", "entry_rel"])
    return df.merge(p, left_on=["manufacturer", "model_line", "year"], right_on=["make", "model_line", "year"],
                    how="left", suffixes=("", "_np")).drop(columns=["make"])


def main(names=("eu_v9", "eu_v9 + size")):
    t0 = time.time()
    base_cfg = replace(EU_V9_CONFIG, model_params={**EU_V9_CONFIG.model_params, "n_jobs": 4})
    print("Loading eu_v9's frame ...")
    df = load_frame(base_cfg, log_dir=None)
    n = len(df)
    df = add_new_price(add_size(df))
    assert len(df) == n, "the new-price merge must not duplicate rows"
    extra = SIZE_COLS + ["hp_per_ton"] + NEW_PRICE_COLS
    print("known: " + ", ".join(f"{c} {df[c].notna().mean():.1%}" for c in extra))

    # size and new price come from the identity (known in the minimal form); hp_per_ton
    # goes and comes with the engine
    for c in SIZE_COLS + NEW_PRICE_COLS:
        if c not in E.FORM_REQUIRED_FEATURES:
            E.FORM_REQUIRED_FEATURES.append(c)
    for c in extra:
        if c not in E.FORM_FEATURES:
            E.FORM_FEATURES.append(c)
    E.DROPOUT_GROUPS[0] = ["engine_hp", "engine_liters", "hp_per_ton"]

    train, val = df[df["split"] == "train"], df[df["split"] == "val"].reset_index(drop=True)
    table = R.support_table(train)
    brands, lines = R.known_sets(table)
    buckets = np.array([R.support_bucket(table, brands, lines, *r) for r in
                        zip(val["manufacturer"], val["model_line"], val["variant_tier"], val["year"])])

    results = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    results["coverage"] = {c: float(df[c].notna().mean()) for c in extra}
    for name in names:
        cfg = replace(base_cfg, numeric_features=base_cfg.numeric_features + VARIANTS[name])
        t = time.time()
        print(f"Fitting {name} on {len(train):,} train rows ...")
        feats = cfg.numeric_features + cfg.categorical_features
        model = fit_eu_model(cfg, train)
        results[name] = score(model, val, feats, buckets)
        a = results[name]
        print(f"  {name}: val MAE full {a['full form']['all']['mae']:,.0f} / minimal "
              f"{a['minimal form']['all']['mae']:,.0f}  ({time.time() - t:.0f}s)")
        if VARIANTS[name]:
            try:
                results.setdefault("gain_share", {})[name] = _gain_share(model, VARIANTS[name])
            except Exception as exc:                      # a report nicety, never worth losing the run
                print(f"  (gain shares skipped: {exc})")
        RESULTS.write_text(json.dumps(results, indent=1), encoding="utf-8")

    write_report(results, time.time() - t0)
    print(f"Done in {(time.time() - t0) / 60:.1f} min -> {REPORT}")


def _gain_share(model, cols) -> dict:
    """Share of the boosted trees' total gain per size column (one-hot columns summed back)."""
    reg = model.regressor_.named_steps["regressor"]
    names = model.regressor_.named_steps["preprocess"].get_feature_names_out()
    gain = reg.get_booster().get_score(importance_type="total_gain")
    tot = sum(gain.values())
    imp = {}
    for f, v in gain.items():
        col = names[int(f[1:])] if f.startswith("f") and f[1:].isdigit() else f
        col = col.split("__", 1)[-1]
        imp[col] = imp.get(col, 0) + v / tot
    return {c: round(imp.get(c, 0) * 100, 2) for c in cols}


def write_report(res, secs):
    base = res["eu_v9"]
    others = [k for k in VARIANTS if k != "eu_v9" and k in res]
    lines = ["# Size, weight and new price as features (val, 2026-12-22)", "",
             "eu_v9's settings and data, fit on train, scored on val. `size` = the catalog's length, width, "
             "height and curb weight for the car's line, version tier and year (known from the identity alone) "
             "plus power per tonne (only when the engine is given). `new price` = the UK entry price of the "
             "line that year divided by a typical new car's (src/new_prices_uk.py; DVM-CAR, years after "
             "a line's last DVM year borrow its last price).", "",
             "Feature coverage: " + ", ".join(f"{k} {v:.1%}" for k, v in res["coverage"].items()), ""]
    for name, g in res.get("gain_share", {}).items():
        lines.append(f"Share of the model's total gain, {name}: " + ", ".join(f"{k} {v}%" for k, v in g.items()))
    lines.append("")
    for scen in ("full form", "minimal form"):
        head = "| cars | n | MAE eu_v9 | " + " | ".join(f"{o.replace('eu_v9 ', '')}" for o in others) + " |"
        lines += [f"## {scen}", "", "MAE in EUR, change vs eu_v9 in brackets.", "", head,
                  "|---|---:|---:|" + "---:|" * len(others)]
        for k, x in base[scen].items():
            cells = []
            for o in others:
                y = res[o][scen].get(k)
                cells.append(f"{y['mae']:,.0f} ({(y['mae'] / x['mae'] - 1) * 100:+.1f}%)" if y else "")
            lines.append(f"| {k} | {x['n']:,} | {x['mae']:,.0f} | " + " | ".join(cells) + " |")
        lines.append("")
    lines.append(f"Last run {secs / 60:.0f} min. Script: `src/experiment_size.py` (variant names as arguments).")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    import sys
    main(sys.argv[1:] or ("eu_v9", "eu_v9 + size"))
