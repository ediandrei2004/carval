"""
Data audit, measured part: what is each kind of extra listing information
worth to the model, and how accurate can a price model get at all?

1. Value of information — eu_v3 (form features) plus one group at a time,
   fit on train, scored on VAL with that information known:
     equipment (156 standardized option flags), condition (service history,
     non-smoking, previous owners), seller/market (dealer, country, rental),
     trim keywords (performance / style words parsed from model_version).
2. Top equipment items by XGBoost gain.
3. Noise floor — near-identical listings (same make, model, version text,
   year, fuel, gearbox, mileage band): how far is each listing's asking price
   from the median of its twins? No model can beat this spread.

Usage:
    python -m src.audit_data      -> reports/data_audit_measured.json
"""
from dataclasses import replace
from datetime import datetime
from pathlib import Path
import ast
import json
import re
import time

import numpy as np
import pandas as pd

from .config import EU_V3_CONFIG
from .data_loading_eu import load_eu_data
from .evaluation import assign_split, price_metrics
from .train_eu import fit_eu_model

REPORTS_DIR = Path("reports")
EQUIPMENT_COLS = ["equipment_comfort", "equipment_safety",
                  "equipment_entertainment", "equipment_extra"]

# Trim words whose effect was checked in the exploratory audit (engine unknown).
TRIM_PATTERNS = {
    "trim_performance": r"\b(gt3|gt4|gt2|turbo s|quadrifoglio|competition|cs|csl|black series|rs|amg [0-9]{2}|[0-9]{2} amg)\b",
    "trim_sport": r"\b(gts|m ?sport|amg ?line|s ?line|r ?design|veloce|sport ?line|allgrip)\b",
    "trim_lux": r"\b(luxury|exclusive|inscription|platinum|premium plus|summum|individual)\b",
    "trim_base": r"\b(advantage|business|momentum|progressive|essential|base|core|club|comfort)\b",
}


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def add_equipment_flags(df: pd.DataFrame) -> tuple[pd.DataFrame, list]:
    """One 0/1 column per equipment item; NaN when the listing has no list."""
    flag_frames = []
    for col in EQUIPMENT_COLS:
        parsed = df[col].map(lambda v: ast.literal_eval(v) if isinstance(v, str) and v.startswith("[") else None)
        items = sorted({i for lst in parsed.dropna() for i in lst})
        has_list = parsed.map(lambda x: bool(x))
        block = pd.DataFrame(
            {f"eq_{_slug(i)}": parsed.map(lambda x, i=i: (i in x) if x else np.nan) for i in items},
            index=df.index,
        ).astype(float)
        block[~has_list.to_numpy()] = np.nan
        flag_frames.append(block)
    flags = pd.concat(flag_frames, axis=1)
    flags = flags.loc[:, ~flags.columns.duplicated()]
    return pd.concat([df, flags], axis=1), list(flags.columns)


def add_trim_flags(df: pd.DataFrame) -> tuple[pd.DataFrame, list]:
    mv = df["model_version"].fillna("").astype(str).str.lower()
    mv = mv.str.replace(r"[^a-z0-9]+", " ", regex=True)
    flags = pd.DataFrame({name: mv.str.contains(pat, regex=True).astype(float)
                          for name, pat in TRIM_PATTERNS.items()}, index=df.index)
    return pd.concat([df, flags], axis=1), list(TRIM_PATTERNS)


def value_of_information(df, groups) -> list:
    train, val = df[df.split == "train"], df[df.split == "val"]
    base = EU_V3_CONFIG
    rows = []
    variants = {"form only (eu_v3)": ([], [])}
    for name, (num, cat) in groups.items():
        variants[f"+ {name}"] = (num, cat)
    all_num = [c for n, _ in groups.values() for c in n]
    all_cat = [c for _, c in groups.values() for c in c]
    variants["+ everything"] = (all_num, all_cat)

    for name, (num, cat) in variants.items():
        t = time.time()
        cfg = replace(base, numeric_features=base.numeric_features + num,
                      categorical_features=base.categorical_features + cat)
        feats = cfg.numeric_features + cfg.categorical_features
        model = fit_eu_model(cfg, train)
        m = price_metrics(val["price"], model.predict(val[feats]))
        rows.append({"variant": name, "n_features": len(feats), **m})
        print(f"  {name:<22} MAE {m['mae']:>7,.0f}  MdAPE {m['mdape']:5.1f}%  "
              f"within10 {m['within_10']:5.1f}%  ({time.time() - t:.0f}s)")
        if name == "+ equipment":
            eq_model = (model, feats)
    return rows, eq_model


def top_equipment(eq_model, flag_cols, k=20) -> list:
    model, _ = eq_model
    pipe = model.regressor_
    names = pipe.named_steps["preprocess"].get_feature_names_out()
    gain = pipe.named_steps["regressor"].get_booster().get_score(importance_type="total_gain")
    total = sum(gain.values())
    by_name = {names[int(f[1:])].split("__", 1)[-1]: g / total for f, g in gain.items()}
    eq = sorted(((n, s) for n, s in by_name.items() if n in flag_cols), key=lambda x: -x[1])
    return [{"item": n, "gain_share_pct": round(s * 100, 2)} for n, s in eq[:k]]


def noise_floor(df: pd.DataFrame) -> dict:
    d = df.copy()
    d["mv"] = d["model_version"].fillna("").astype(str).str.lower().str.replace(r"[^a-z0-9]+", " ", regex=True).str.strip()
    d["km_band"] = (d["mileage"] // 10_000).astype(int)
    key = ["manufacturer", "model", "mv", "year", "fuel_type", "transmission", "km_band"]
    d = d[d["mv"].str.len() > 0]
    g = d.groupby(key)["price"]
    d["n"] = g.transform("size")
    d = d[d["n"] >= 3]
    # leave-one-out median of the listing's twins
    loo = []
    for _, grp in d.groupby(key)["price"]:
        p = grp.to_numpy()
        for i in range(len(p)):
            others = np.delete(p, i)
            loo.append(abs(p[i] - np.median(others)) / p[i])
    loo = np.array(loo)
    return {"listings_in_twin_groups": int(len(loo)), "groups": int(d.groupby(key).ngroups),
            "mdape_pct": float(np.median(loo) * 100),
            "within_10_pct": float((loo <= 0.10).mean() * 100),
            "within_20_pct": float((loo <= 0.20).mean() * 100)}


def run():
    t0 = time.time()
    df = load_eu_data()
    df["split"] = assign_split(df["id"])
    df, eq_cols = add_equipment_flags(df)
    df, trim_cols = add_trim_flags(df)
    print(f"[audit] {len(df):,} rows, {len(eq_cols)} equipment flags")

    groups = {
        "equipment": (eq_cols, []),
        "condition": (["has_full_service_history", "non_smoking", "nr_prev_owners"], []),
        "seller/market": (["seller_is_dealer"], ["country_code"]),
        "trim keywords": (trim_cols, []),
    }
    print("[audit] value of information (VAL):")
    voi, eq_model = value_of_information(df, groups)
    top_eq = top_equipment(eq_model, eq_cols)
    print("[audit] top equipment by gain:", ", ".join(f"{x['item']} {x['gain_share_pct']}%" for x in top_eq[:10]))

    print("[audit] noise floor ...")
    nf = noise_floor(df)
    print(f"  {nf}")

    REPORTS_DIR.mkdir(exist_ok=True)
    out = {"generated": datetime.now().isoformat(timespec="seconds"),
           "value_of_information_val": voi, "top_equipment": top_eq, "noise_floor": nf}
    (REPORTS_DIR / "data_audit_measured.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"[audit] wrote reports/data_audit_measured.json ({time.time() - t0:.0f}s)")
    return out


if __name__ == "__main__":
    run()
