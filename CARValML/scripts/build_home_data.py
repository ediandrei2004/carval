"""
Numbers for the home page, all from the real listings and the live model.

Usage (from CARValML/):
    .venv\\Scripts\\python.exe scripts\\build_home_data.py
    -> carvalfrontend/data/home.json   (rerun after a new model goes live)

  listings  ~16 real AutoScout24 2025 listings, each with the model's verdict on its
            asking price (the moving strip on the home page)
  brands    the most listed brands: listings and the usual asking-price range
  factors   what makes a car hold its value, measured in the data:
              - age and km: one regression within the same make, model line, version
                and dataset (log price ~ age + km), so each is measured with the other fixed
              - fuel: share of the price kept from 0-1 to 4-6 years, base versions, per
                model line, median across lines; plus the head-to-head on lines sold with both
              - gearbox: automatic vs manual asking price, same model and year
"""
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent / "CARValAPI"))

import numpy as np
import pandas as pd

from app.schemas.car_schema import CarInput   # noqa: E402  (the API's own request type)
from app.services import predictor            # noqa: E402  (the served model, exactly as the app uses it)
from src.config import CONFIGS                # noqa: E402
from src.data_sources import load_training_frame  # noqa: E402
from src.taxonomy import segment_lookup, segment_of  # noqa: E402

OUT = ROOT.parent / "carvalfrontend" / "data" / "home.json"
PAGES_OUT = ROOT.parent / "carvalfrontend" / "data" / "listings.json"   # listing pages
N_LISTINGS = 16
N_BRANDS = 10
SEED = 21


# Hand-picked listings shown instead of the random mix (while the listing window is designed: one
# A5 on repeat). Each needs the listing id; title and photo are optional. Photo: the user's own
# picture of a similar car, for local testing only (no licence for a public site).
DEMO = [
    {"id": "07235eef-65e1-4d57-858d-fef58c4ecaff", "title": "Audi A5 Sportback 40 TDI quattro S line",
     "photo": "/listings/audi-a5-sportback.jpg"},
]


def _known(v):
    return v if isinstance(v, str) and v and v != "unknown" else None


def _record(r, seg, title=None, photo=None):
    """One listing with everything the listing window shows, priced by the served model."""
    car = CarInput(manufacturer=r.manufacturer, model=r.model_line, year=int(r.year), mileage=int(r.mileage),
                   fuel_type=r.fuel_type, transmission=r.transmission, drivetrain=_known(r.drivetrain),
                   exterior_color=_known(r.exterior_color), interior_color=_known(r.interior_color),
                   engine=f"{r.engine_liters:.1f}L engine · {int(r.engine_hp)} HP", asking_price=float(r.price))
    res = predictor.predict_car_price(car)
    v = res["deal"]["verdict"]
    v = "good deal" if v in ("good deal", "suspiciously low") else v if v == "fair" else "overpriced"
    gen = next((d["detail"] for d in res["drivers"] if d["factor"] == "Generation"), "")
    return {
        "id": r.id, "title": title, "photo": photo,
        "make": r.manufacturer, "model": r.model_line, "version": str(r.model_version).strip(),
        "generation": gen if gen and "not known" not in gen else None,
        "segment": segment_of(seg, r.manufacturer, r.model_line),
        "year": int(r.year), "reg_month": None if pd.isna(r.reg_month) else int(r.reg_month),
        "mileage": int(r.mileage), "fuel": r.fuel_type, "gearbox": r.transmission, "drivetrain": _known(r.drivetrain),
        "hp": int(r.engine_hp), "liters": float(r.engine_liters),
        "colour": _known(r.exterior_color), "interior": _known(r.interior_color), "country": _known(r.country_code),
        "price": float(r.price), "fair_price": round(res["predicted_price"], -2),
        "low": round(res["price_range_low"], -2), "high": round(res["price_range_high"], -2),
        "typical_low": round(res["typical_low"], -2), "typical_high": round(res["typical_high"], -2),
        "comparable": res["support"]["comparable_listings"],
        "verdict": v, "difference": round(float(r.price) - res["predicted_price"], -2),
        "drivers": [{"factor": d["factor"], "detail": d["detail"], "eur": d["effect_eur"]} for d in res["drivers"][:4]],
    }


CURVE_KM = list(range(0, 300_001, 10_000))
N_SIMILAR = 6
N_GEN_EXAMPLES = 2
GEN_PHOTOS = ROOT / "data" / "reference" / "generation_photos.csv"   # Wikimedia Commons photos + credits
SNAPSHOTS = [("as24", "Listed in 2025"), ("de2023", "Listed in Germany, 2023")]


def _snapshot(rows: pd.DataFrame) -> dict | None:
    """One market snapshot of a generation: how many, the usual asking price, the usual km.
    Each dataset stays separate: a 2023 price is not a 2025 price (the car aged two years)."""
    if len(rows) < 5:
        return None
    out = {"listings": int(len(rows)), "median": float(round(rows["price"].median(), -2)),
           "km": int(round(rows["mileage"].median(), -3)), "years": [int(rows["year"].min()), int(rows["year"].max())]}
    if len(rows) >= 20:   # a middle half from a handful of cars would be noise
        out["low"], out["high"] = (float(round(rows["price"].quantile(q), -2)) for q in (0.25, 0.75))
    return out


def _generation_story(r, df: pd.DataFrame, same: pd.Series, seg, gens: pd.DataFrame, current: str) -> list[dict]:
    """Each generation of this model line (same version tier, so an A5 page doesn't count RS 5s):
    a photo, its market in each snapshot, and real 2025 listings of it, priced by the model today."""
    from src.generations import assign_generations
    photos = pd.read_csv(GEN_PHOTOS) if GEN_PHOTOS.exists() else pd.DataFrame(columns=["make", "model_line", "gen_code"])
    pool = df[same & (df["id"] != r.id)]
    pool = pool.assign(gen=assign_generations(pool, gens)["gen_code"].to_numpy())
    out = []
    for x in gens[(gens["make"] == r.manufacturer) & (gens["model_line"] == r.model_line)].sort_values("gen_start").itertuples():
        of_gen = pool[pool["gen"] == f"{r.model_line} {x.generation}"]
        market = [{"label": label, **snap} for src_, label in SNAPSHOTS
                  if (snap := _snapshot(of_gen[of_gen["source"] == src_])) is not None]
        # examples: the 2025 listings closest to that generation's usual car (price and km)
        now = of_gen[(of_gen["source"] == "as24") & of_gen["engine_hp"].notna() & of_gen["engine_liters"].between(0.6, 7)
                     & of_gen["transmission"].isin(["Automatic", "Manual"])]
        if len(now):
            typical = (np.log(now["price"]) - np.log(now["price"].median())).abs() * 4                       + (now["mileage"] - now["mileage"].median()).abs() / 50_000
            now = now.assign(d=typical).sort_values("d").drop_duplicates("year").head(N_GEN_EXAMPLES)
        examples = [_record(e, seg) for e in now.itertuples()]
        ph = photos[(photos["make"] == r.manufacturer) & (photos["model_line"] == r.model_line)
                    & (photos["gen_code"] == x.generation)]
        out.append({
            "code": x.generation, "from": int(x.gen_start), "to": None if pd.isna(x.gen_end) else int(x.gen_end),
            "facelift": None if pd.isna(x.facelift_year) else int(x.facelift_year),
            "note": x.note if isinstance(x.note, str) else None, "current": x.generation == current,
            "photo": None if ph.empty else {k: str(ph.iloc[0][k]) for k in ("photo", "author", "license", "license_url", "source")},
            "market": market,
            "examples": [{k: e[k] for k in ("id", "make", "model", "version", "segment", "year", "mileage", "fuel", "gearbox",
                                            "hp", "liters", "price", "fair_price", "verdict", "difference", "country")}
                         for e in examples],
        })
    return out


def _page(rec: dict, r, df: pd.DataFrame, seg, gens: pd.DataFrame) -> dict:
    """Everything the listing page shows (carvalfrontend/app/listings/[id]): the full price
    breakdown, this car's price-vs-km curve, its generations with their markets, and the most
    similar 2025 listings, all from the served model and the real listings."""
    car = CarInput(manufacturer=r.manufacturer, model=r.model_line, year=int(r.year), mileage=int(r.mileage),
                   fuel_type=r.fuel_type, transmission=r.transmission, drivetrain=_known(r.drivetrain),
                   exterior_color=_known(r.exterior_color), interior_color=_known(r.interior_color),
                   engine=f"{r.engine_liters:.1f}L engine · {int(r.engine_hp)} HP", asking_price=float(r.price))
    full = predictor.predict_car_price(car)
    curve = predictor.predict_curve(car, CURVE_KM)["points"]

    same = (df["manufacturer"] == r.manufacturer) & (df["model_line"] == r.model_line) & (df["variant_tier"] == r.variant_tier)
    near = df[same & (df["source"] == "as24") & (df["id"] != r.id) & ((df["year"] - r.year).abs() <= 1)
              & df["engine_hp"].notna() & df["engine_liters"].between(0.6, 7)
              & df["transmission"].isin(["Automatic", "Manual"])]
    near = near.assign(dist=(near["mileage"] - r.mileage).abs() / 20_000 + (near["engine_hp"] - r.engine_hp).abs() / 30
                       + (near["year"] - r.year).abs()).nsmallest(N_SIMILAR, "dist")
    similar = [_record(s, seg) for s in near.itertuples()]

    current = (rec.get("generation") or "").replace(f"{r.model_line} ", "").split(",")[0].strip()
    return {
        **rec,
        "body_type": _known(r.body_type), "age": int(r.car_age), "listing_year": int(r.listing_year),
        "baseline": full["baseline_price"],
        "drivers_all": full["drivers"],
        "curve": curve,
        "generations": _generation_story(r, df, same, seg, gens, current),
        "similar": [{k: s[k] for k in ("id", "make", "model", "generation", "segment", "year", "mileage", "fuel",
                                        "gearbox", "hp", "price", "fair_price", "verdict", "difference", "country")}
                    for s in similar],
    }


def _listings(df: pd.DataFrame, seg) -> list[dict]:
    """The DEMO listings if any, else real 2025 listings with complete specs, one or two per brand,
    in a believable mix of verdicts."""
    if DEMO:
        rows = df.set_index("id", drop=False)
        return [_record(rows.loc[d["id"]], seg, d.get("title"), d.get("photo")) for d in DEMO]
    pool = df[(df["source"] == "as24") & df["engine_hp"].notna() & df["engine_liters"].between(0.6, 7)
              & df["transmission"].isin(["Automatic", "Manual"]) & df["price"].between(4_000, 150_000)
              & df["car_age"].between(1, 14) & df["model_version"].astype(str).str.len().between(4, 40)]
    pool = pool.sample(frac=1, random_state=SEED)
    picked, per_make, verdicts = [], {}, {}
    want = {"good deal": 6, "fair": 6, "overpriced": 4}         # a believable mix, not all bargains
    for r in pool.itertuples():
        if per_make.get(r.manufacturer, 0) >= 2:
            continue
        rec = _record(r, seg)
        if rec["comparable"] < 50:                                # keep to cars the model knows well
            continue
        if verdicts.get(rec["verdict"], 0) >= want[rec["verdict"]]:
            continue
        verdicts[rec["verdict"]] = verdicts.get(rec["verdict"], 0) + 1
        per_make[r.manufacturer] = per_make.get(r.manufacturer, 0) + 1
        picked.append(rec)
        if len(picked) >= N_LISTINGS:
            break
    order = {"good deal": 0, "fair": 1, "overpriced": 2}
    rng = np.random.default_rng(SEED)
    return [picked[i] for i in rng.permutation(len(picked))] if picked else sorted(picked, key=lambda x: order[x["verdict"]])


def _brands(df: pd.DataFrame) -> list[dict]:
    out = []
    for mk, s in df.groupby("manufacturer"):
        out.append({"make": mk, "listings": int(len(s)), "models": int(s["model_line"].nunique()),
                    "low": float(s["price"].quantile(0.25).round(-2)), "high": float(s["price"].quantile(0.75).round(-2))})
    return sorted(out, key=lambda b: -b["listings"])[:N_BRANDS]


def _factors(df: pd.DataFrame) -> dict:
    # age and km, each with the other held fixed, within the same car
    d = df[(df["car_age"] <= 15) & (df["mileage"] <= 300_000) & (df["price"] > 1_000)].copy()
    keys = ["manufacturer", "model_line", "variant_tier", "source"]
    d = d[d.groupby(keys)["price"].transform("size") >= 30]
    g = d.groupby(keys)
    X = np.column_stack([d["car_age"] - g["car_age"].transform("mean"),
                         d["mileage"] / 10_000 - (g["mileage"].transform("mean") / 10_000)])
    y = np.log(d["price"]) - g["price"].transform(lambda s: np.log(s).mean())
    b_age, b_km = np.linalg.lstsq(X, y, rcond=None)[0]

    # fuel: share kept from nearly new to five years, base versions, per model line
    base = df[df["variant_tier"] == 0]
    by = ["manufacturer", "model_line", "fuel_type"]
    y0 = base[base["car_age"] <= 1].groupby(by)["price"].agg(["median", "size"])
    y5 = base[base["car_age"].between(4, 6)].groupby(by)["price"].agg(["median", "size"])
    k = y0.join(y5, lsuffix="0", rsuffix="5", how="inner")
    k = k[(k["size0"] >= 30) & (k["size5"] >= 30)]
    k["kept"] = k["median5"] / k["median0"]
    kept = k["kept"].groupby(level="fuel_type").agg(["median", "size"])
    pv = k["kept"].unstack("fuel_type")[["Gasoline", "Diesel"]].dropna()

    # gearbox: same model and year, automatic vs manual asking price
    m = df[df["transmission"].isin(["Automatic", "Manual"])]
    gb = m.groupby(["manufacturer", "model_line", "year", "transmission"])["price"].agg(["median", "size"])
    gb = gb[gb["size"] >= 10]["median"].unstack("transmission").dropna()

    return {
        "per_year_pct": round(float(np.expm1(b_age)) * 100, 1),
        "per_10k_km_pct": round(float(np.expm1(b_km)) * 100, 1),
        "petrol_kept_pct": round(float(kept.loc["Gasoline", "median"]) * 100),
        "diesel_kept_pct": round(float(kept.loc["Diesel", "median"]) * 100),
        "fuel_lines_compared": int(len(pv)),
        "diesel_kept_more_share_pct": round(float((pv["Diesel"] > pv["Gasoline"]).mean()) * 100),
        "automatic_premium_pct": round(float((gb["Automatic"] / gb["Manual"]).median() - 1) * 100),
        "gearbox_cells": int(len(gb)),
    }


# body type per listing, as drawn by components/CarSilhouette.tsx. AutoScout24 2025 states it;
# the 2023 German file doesn't, so its model name ("Passat Variant", "A4 Avant", "Golf Cabrio")
# or else the size class decides.
AS24_BODY = {"Sedan": "sedan", "Station wagon": "estate", "Coupe": "coupe", "Convertible": "convertible",
             "Compact": "hatchback", "Off-Road/Pick-up": "suv", "Van": "mpv", "Transporter": "van"}
ESTATE_RE = r"(?i)\b(variant|avant|touring|kombi|estate|break|sw|sports ?tourer|shooting ?brake|t-modell|allroad|alltrack)\b"
CONVERTIBLE_RE = r"(?i)\b(cabrio\w*|convertible|roadster|spider|spyder)\b"
COUPE_RE = r"(?i)\bcoup[eé]\b"
TYPE_LABEL = {"sedan": "Sedan", "estate": "Estate", "hatchback": "Hatchback", "suv": "SUV", "coupe": "Coupe",
              "convertible": "Convertible", "mpv": "MPV", "van": "Van", "pickup": "Pickup", "supercar": "Supercar"}


def _kind_from_segment(segment: str) -> str:
    s = str(segment).upper()
    if s.startswith("SUV"):
        return "suv"
    return {"MPV": "mpv", "VAN": "van", "PICKUP": "pickup", "SUPER": "supercar",
            "SPORTS": "coupe", "GT": "coupe", "D": "sedan", "E": "sedan", "F": "sedan"}.get(s, "hatchback")


def _types(df: pd.DataFrame) -> list[dict]:
    text = df["model"].astype(str) + " " + df["model_version"].astype(str)
    from_segment = df["segment"].map(_kind_from_segment)
    from_name = np.select([text.str.contains(CONVERTIBLE_RE), text.str.contains(ESTATE_RE), text.str.contains(COUPE_RE)],
                          ["convertible", "estate", "coupe"], default="")
    stated = df["body_type"].map(AS24_BODY).fillna("")
    kind = np.where(stated != "", stated, np.where(from_name != "", from_name, from_segment))
    # the size class knows better for these two: a "Van" body can be a Sprinter, an off-roader a pickup
    seg_kind = from_segment.to_numpy()
    kind = np.where(np.isin(seg_kind, ["pickup", "supercar", "van"]), seg_kind, kind)
    counts = pd.Series(kind).value_counts()
    return [{"kind": k, "label": TYPE_LABEL[k], "count": int(n)} for k, n in counts.items() if k in TYPE_LABEL]


def main():
    cfg = CONFIGS[predictor.ACTIVE_CONFIG]
    df = load_training_frame(cfg.sources)
    seg = segment_lookup()
    listings = _listings(df, seg)
    data = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "model": predictor.ACTIVE_CONFIG,
        "listings_total": int(len(df)),
        "brands_total": int(df["manufacturer"].nunique()),
        # the featured car: the first DEMO listing for now (more photos once real listings exist)
        "featured": {**listings[0], "photos": [listings[0]["photo"]] if listings[0].get("photo") else []},
        "listings": listings,
        "types": _types(df),
        "brands": _brands(df),
        "factors": _factors(df),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")

    # one page per listing shown on the home page
    from src.generations import load_generations, pinned_path
    gens = load_generations(pinned_path(cfg.version_tag))
    rows = df.set_index("id", drop=False)
    pages = {}
    for rec in listings:
        if rec["id"] in pages:
            continue
        page = _page(rec, rows.loc[rec["id"]], df, seg, gens)
        page["photos"] = [rec["photo"]] if rec.get("photo") else []
        pages[rec["id"]] = page
    PAGES_OUT.write_text(json.dumps(pages, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"[HOME] {len(pages)} listing pages -> {PAGES_OUT}")
    print(f"[HOME] {len(data['listings'])} listings, {len(data['brands'])} brands, factors {data['factors']} -> {OUT}")


if __name__ == "__main__":
    main()
