"""
Numbers for the home page: real example valuations from the served model, popular
models with what they usually cost at ~5 years, and which models keep their value.

Usage (from CARValML/):
    .venv\\Scripts\\python.exe scripts\\build_home_data.py
    -> carvalfrontend/data/home.json   (rerun after a new model goes live)

Listing statistics are asking prices from the training data (both snapshots; at the
same age the 2023 and 2025 markets price alike, reports/dataset_de2023.md).
"""
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent / "CARValAPI"))

import pandas as pd

from app.schemas.car_schema import CarInput   # noqa: E402  (the API's own request type)
from app.services import predictor            # noqa: E402  (the served model, exactly as the app uses it)
from src.config import CONFIGS                # noqa: E402
from src.data_sources import load_training_frame  # noqa: E402

OUT = ROOT.parent / "carvalfrontend" / "data" / "home.json"

EXAMPLES = [
    dict(manufacturer="Volkswagen", model="Passat", year=2010, mileage=190000, fuel_type="Diesel",
         engine="2.0L 4-cyl diesel · 170 HP", transmission="Automatic", generation="B6", label="2.0 TDI DSG"),
    dict(manufacturer="Volkswagen", model="Golf", year=2017, mileage=95000, fuel_type="Gasoline",
         engine="1.4L 4-cyl petrol · 125 HP", label="1.4 TSI"),
    dict(manufacturer="BMW", model="3 Series", variant="320d", year=2019, mileage=90000, fuel_type="Diesel", label="320d"),
    dict(manufacturer="Skoda", model="Octavia", year=2018, mileage=120000, fuel_type="Diesel", label="2.0 TDI"),
    dict(manufacturer="Porsche", model="911", year=2014, mileage=60000, fuel_type="Gasoline", label="Carrera"),
    dict(manufacturer="Dacia", model="Duster", year=2020, mileage=60000, fuel_type="Gasoline", label="petrol"),
]
POPULAR_MAX = 12
MIN_N = 80           # listings per age band for a retention figure


def _segment(make, line):
    from src.taxonomy import segment_lookup, segment_of
    return segment_of(segment_lookup(), make, line)


def main():
    cfg = CONFIGS[predictor.ACTIVE_CONFIG]
    df = load_training_frame(cfg.sources)

    # ── example valuations, exactly as the app would answer ──
    examples = []
    for ex in EXAMPLES:
        label = ex.pop("label")
        r = predictor.predict_car_price(CarInput(**ex))
        gen = next((d["detail"] for d in r["drivers"] if d["factor"] == "Generation"), None)
        examples.append({
            "make": ex["manufacturer"], "model": ex["model"], "variant": ex.get("variant"), "spec": label,
            "year": ex["year"], "mileage": ex["mileage"], "generation": gen if gen and "not known" not in gen else None,
            "segment": _segment(ex["manufacturer"], ex["model"]),
            "price": round(r["predicted_price"], -2), "low": round(r["price_range_low"], -2),
            "high": round(r["price_range_high"], -2), "comparable": r["support"]["comparable_listings"],
        })

    # ── popular models: most listed lines, at most two per brand, priced at 4-6 years ──
    counts = df.groupby(["manufacturer", "model_line"]).size().sort_values(ascending=False)
    popular, per_make = [], {}
    for (mk, line), n in counts.items():
        if line == "unknown" or per_make.get(mk, 0) >= 2:
            continue
        mid = df[(df["manufacturer"] == mk) & (df["model_line"] == line) & df["car_age"].between(4, 6)]["price"]
        if len(mid) < MIN_N:
            continue
        per_make[mk] = per_make.get(mk, 0) + 1
        popular.append({"make": mk, "model": line, "segment": _segment(mk, line), "listings": int(n),
                        "low": float(mid.quantile(0.25).round(-2)), "high": float(mid.quantile(0.75).round(-2))})
        if len(popular) >= POPULAR_MAX:
            break

    # ── value retention: median price at 4-6 years vs 0-1 years, base versions only, electric and
    #    combustion apart (a new electric Megane vs a 5-year-old petrol one is two different cars) ──
    base = df[df["variant_tier"] == 0].assign(electric=lambda d: d["fuel_type"].eq("Electric"))
    keys = ["manufacturer", "model_line", "electric"]
    young = base[base["car_age"] <= 1].groupby(keys)["price"].agg(["median", "size"])
    older = base[base["car_age"].between(4, 6)].groupby(keys)["price"].agg(["median", "size"])
    both = young.join(older, lsuffix="_new", rsuffix="_5y", how="inner")
    both = both[(both["size_new"] >= MIN_N) & (both["size_5y"] >= MIN_N)]
    both["kept"] = both["median_5y"] / both["median_new"]
    def rows(t):
        return [{"make": mk, "model": line, "electric": bool(ev), "segment": _segment(mk, line),
                 "kept_pct": round(float(r["kept"]) * 100),
                 "new": float(round(r["median_new"], -2)), "five": float(round(r["median_5y"], -2))}
                for (mk, line, ev), r in t.iterrows()]
    retention = {"best": rows(both.sort_values("kept", ascending=False).head(5)),
                 "worst": rows(both.sort_values("kept").head(5)), "models_compared": int(len(both))}

    data = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "model": predictor.ACTIVE_CONFIG,
        "listings": int(len(df)),
        "brands": int(df["manufacturer"].nunique()),
        "models": int(df.groupby(["manufacturer", "model_line"]).ngroups),
        "examples": examples,
        "popular": popular,
        "retention": retention,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"[HOME] {len(examples)} examples, {len(popular)} popular models, "
          f"retention over {retention['models_compared']} models -> {OUT}")


if __name__ == "__main__":
    main()
