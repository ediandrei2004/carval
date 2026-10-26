"""
Build the form's dropdown data from the car catalog + the AutoScout24 listings.

Catalog-driven, so the form offers every EU brand and model line the catalog
knows, not only the ~25 brands in our listings, and engines know their years
(a 2012 RS 5 is a 4.2 V8, a 2019 one a 2.9 V6).

Output (written straight into the frontend, loaded per brand on demand):
  carvalfrontend/public/lookup/index.json
      { makes: [ { name, slug, tier, has_data, lines } ] }
  carvalfrontend/public/lookup/<slug>.json
      { make, lines: [ { line, segment, listings, has_data, exterior_colors, interior_colors,
          generations: [ { code, from, to, facelift } ],
          variants: [ { name, tier, level, listings, years, data_years, transmissions,
                        drivetrains, engines: [ { label, fuel, hp, liters, from, to } ] } ] } ] }

Variants are grouped under their model line the way mobile.de lists them
(A5 · S5 · RS 5), named from the catalog (src/catalog.py); tiers come from
src/taxonomy.py. Catalog values are translated to the model's vocabulary
(fuel "Mild Hybrid" → "Electric/Gasoline", "All Wheel Drive" → "4WD",
"8-speed automatic" → "Automatic").

Also writes data/processed/line_variant_family.json: (make, line, tier) → the
most common old-style model_family in training data (eu_v4 still uses it).

Usage (from CARValML/), with the config the API serves (its listings count as "market data"):
    .venv\\Scripts\\python.exe scripts\\build_eu_ui_lookup.py [eu_v6|eu_v5]
"""
import sys
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.config import CONFIGS
from src.data_loading_eu import load_eu_enriched
from src.data_sources import load_training_frame
from src.generations import load_generations, pinned_path
from src.taxonomy import REF_DIR, VARIANT_NAMES, load_brand_tiers, segment_lookup

FRONTEND_DIR = ROOT.parent / "carvalfrontend" / "public" / "lookup"
FAMILY_MAP_JSON = ROOT / "data" / "processed" / "line_variant_family.json"

YEAR_MIN, YEAR_MAX = 1990, 2026
MIN_LISTINGS_FOR_DATA = 10
MAX_COLORS = 14
_JUNK = {"nan", "none", "null", "other", "others", "unknown"}

FUEL_MAP = {
    "Gasoline": "Gasoline", "Diesel": "Diesel", "Electric": "Electric",
    "Hybrid Gasoline": "Electric/Gasoline", "Mild Hybrid": "Electric/Gasoline", "Hybrid": "Electric/Gasoline",
    "Plug-in Hybrid": "Electric/Gasoline", "Mild Hybrid Diesel": "Electric/Diesel", "Hybrid Diesel": "Electric/Diesel",
    "Liquefied Petroleum Gas (LPG)": "LPG",
}
FUEL_WORD = {"Gasoline": "petrol", "Diesel": "diesel", "Electric": "electric",
             "Electric/Gasoline": "petrol hybrid", "Electric/Diesel": "diesel hybrid", "LPG": "LPG"}
DRIVE_MAP = {"All Wheel Drive": "4WD", "Front Wheel Drive": "Front Wheel Drive", "Rear Wheel Drive": "Rear Wheel Drive"}


def _slug(make: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", make.lower()).strip("-")


def _transmission(t) -> str | None:
    t = str(t).lower()
    if "manual" in t:
        return "Manual"
    if any(k in t for k in ["semi", "sequential", "robot", "smg", "single-clutch"]):
        return "Semi-automatic"
    if any(k in t for k in ["automatic", "cvt", "dsg", "dct", "tiptronic", "pdk", "speed"]):
        return "Automatic"
    return None


def _cyl(n) -> str:
    if pd.isna(n) or n <= 0:
        return ""
    n = int(n)
    return {8: "V8", 10: "V10", 12: "V12", 16: "W16"}.get(n, f"{n}-cyl")


def _engine_label(liters, cyl, fuel, hp) -> str:
    """'4.2L V8 petrol · 450 HP' — the API parses liters and hp back out of it."""
    parts = []
    if fuel != "Electric" and not pd.isna(liters):
        parts.append(f"{liters:.1f}L")
    if fuel != "Electric" and _cyl(cyl):
        parts.append(_cyl(cyl))
    parts.append(FUEL_WORD.get(fuel, "electric" if fuel == "Electric" else ""))
    return f"{' '.join(p for p in parts if p)} · {int(hp)} HP"


def _values(series: pd.Series, max_items: int | None = None) -> list[str]:
    s = series.dropna().astype(str).str.strip()
    s = s[(s.str.len() > 0) & (~s.str.lower().isin(_JUNK))]
    vals = list(s.value_counts().index)
    return vals[:max_items] if max_items else vals


def _catalog_engines() -> pd.DataFrame:
    e = pd.read_csv(REF_DIR / "catalog" / "engines.csv")
    ph = pd.read_csv(REF_DIR / "catalog" / "phases.csv", usecols=["make", "model_line", "phase_start", "phase_end"])
    e = e.merge(ph, on=["make", "model_line", "phase_start"], how="left")
    e = e[e["power_hp"].between(30, 2000)]
    e["fuel"] = e["fuel_type"].map(FUEL_MAP)
    e["liters"] = (e["displacement_cc"] / 1000).round(1)
    e["year_to"] = e["phase_end"].fillna(YEAR_MAX).clip(upper=YEAR_MAX).astype(int)
    e["year_from"] = e["phase_start"].clip(lower=YEAR_MIN).astype(int)
    e = e[e["year_to"] >= YEAR_MIN]
    e["trans"] = e["transmission"].map(_transmission)
    e["drive"] = e["drivetrain"].map(DRIVE_MAP)
    e["key"] = e["make"].str.lower() + "|" + e["model_line"].str.lower()
    return e


def _phase_generation(phase_start: int, gens: list[dict]) -> str | None:
    """Which real generation a catalog phase belongs to: the one launched within ±1 year
    of the phase (catalog and draft dates can differ by a year), otherwise the latest one
    launched before it (a facelift phase)."""
    if not gens:
        return None
    near = [g for g in gens if abs(g["from"] - phase_start) <= 1]
    if near:
        return min(near, key=lambda g: (abs(g["from"] - phase_start), -g["from"]))["code"]
    before = [g for g in gens if g["from"] <= phase_start]
    return max(before, key=lambda g: g["from"])["code"] if before else None


def _engine_options(eng: pd.DataFrame, gens: list[dict] | None = None) -> list[dict]:
    """One option per distinct engine, with the years it was available and the real
    generations it was offered in (an engine can carry over: the A5's 2.0 TDI 190 hp
    was in the facelifted 8T and in the F5)."""
    if eng.empty:
        return []
    eng = eng.assign(hp=eng["power_hp"].round(),
                     gen=[_phase_generation(int(s), gens or []) for s in eng["phase_start"]])
    g = (eng.groupby(["liters", "cylinders", "fuel", "hp"], dropna=False)
            .agg(year_from=("year_from", "min"), year_to=("year_to", "max"),
                 gens=("gen", lambda s: sorted({x for x in s if isinstance(x, str)}))).reset_index())
    out = []
    for r in g.sort_values(["hp", "liters"]).itertuples():
        fuel = r.fuel if isinstance(r.fuel, str) else None
        out.append({"label": _engine_label(r.liters, r.cylinders, fuel, r.hp), "fuel": fuel, "hp": int(r.hp),
                    "liters": None if pd.isna(r.liters) else float(r.liters),
                    "from": int(r.year_from), "to": int(r.year_to), "gens": list(r.gens)})
    # same label in several year spans → one entry spanning them
    merged = {}
    for o in out:
        m = merged.setdefault(o["label"], dict(o))
        m["from"], m["to"] = min(m["from"], o["from"]), max(m["to"], o["to"])
        m["gens"] = sorted(set(m["gens"]) | set(o["gens"]))
    return list(merged.values())


def main(config_name: str = "eu_v7") -> None:
    cfg = CONFIGS[config_name]
    print(f"[LOOKUP] loading the {config_name} training listings + taxonomy (takes a minute) ...")
    df = load_training_frame(cfg.sources) if cfg.sources else load_eu_enriched()
    df = df[df["model_line"].notna() & (df["model_line"] != "unknown")]
    df["key"] = df["manufacturer"].str.lower() + "|" + df["model_line"].str.lower()
    eng = _catalog_engines()
    lines_cat = pd.read_csv(REF_DIR / "catalog" / "lines.csv")
    seg = segment_lookup()      # case-insensitive; hand-set segments win
    tiers = load_brand_tiers().set_index("brand")["tier"].to_dict()
    makes_scope = sorted(set(pd.read_csv(REF_DIR / "eu_makes.csv")["make"]))
    common_ext = _values(df["exterior_color"], MAX_COLORS)
    common_int = _values(df["interior_color"], MAX_COLORS)

    # real generations per line (generations.csv): the form offers a choice when a
    # year had two of them (2010 Passat: B6 or B7)
    gens_by_line = {}
    # only the generations the served model was trained with (its pinned copy)
    for r in load_generations(pinned_path(cfg.version_tag)).itertuples():
        gens_by_line.setdefault(f"{r.make.lower()}|{r.model_line.lower()}", []).append({
            "code": r.generation, "from": int(r.gen_start),
            "to": None if pd.isna(r.gen_end) else int(r.gen_end),
            "facelift": None if pd.isna(r.facelift_year) else int(r.facelift_year),
        })

    family_map = {}
    for (mk, line, tier), g in df.groupby(["manufacturer", "model_line", "variant_tier"]):
        family_map[f"{mk}|{line}|{int(tier)}"] = g["model_family"].mode().iat[0]

    # every (make, line) from the catalog, plus listing lines the catalog lacks
    pairs = {(m, l) for m, l in zip(lines_cat["make"], lines_cat["model_line"])}
    cat_keys = {f"{m.lower()}|{l.lower()}" for m, l in pairs}
    pairs |= {(m, l) for m, l, k in zip(df["manufacturer"], df["model_line"], df["key"]) if k not in cat_keys}

    FRONTEND_DIR.mkdir(parents=True, exist_ok=True)
    for old in FRONTEND_DIR.glob("*.json"):
        old.unlink()
    index, n_lines, n_variants = [], 0, 0
    for make in makes_scope:
        out_lines = []
        for _, line in sorted((p for p in pairs if p[0] == make), key=lambda p: p[1].lower()):
            key = f"{make.lower()}|{line.lower()}"
            le, ld = eng[eng["key"] == key], df[df["key"] == key]
            variants = []
            tiers_present = sorted(set(le["variant_tier"].dropna().astype(int)) | set(ld["variant_tier"].astype(int)))
            for tier in tiers_present:
                lt, dt = le[le["variant_tier"] == tier], ld[ld["variant_tier"] == tier]
                names = list(lt.groupby("variant").size().sort_values(ascending=False).index)
                if tier > 0:
                    names = [n for n in names if n.lower() != line.lower()]
                names = names or [line if tier == 0 else f"{line} ({VARIANT_NAMES[tier]})"]
                data_years = sorted(set(dt["year"].astype(int)), reverse=True)
                for name in names:
                    ne = lt[lt["variant"] == name] if name in set(lt["variant"]) else lt
                    years = set(data_years)
                    for a, b in zip(ne["year_from"], ne["year_to"]):
                        years.update(range(a, b + 1))
                    years = sorted((y for y in years if YEAR_MIN <= y <= YEAR_MAX), reverse=True)
                    if not years:
                        continue
                    variants.append({
                        "name": name, "tier": int(tier), "level": VARIANT_NAMES[int(tier)],
                        "listings": int(len(dt)), "years": years, "data_years": data_years,
                        "transmissions": list(dict.fromkeys(_values(dt["transmission"]) + _values(ne["trans"]))),
                        "drivetrains": list(dict.fromkeys(_values(dt["drivetrain"]) + _values(ne["drive"]))),
                        "engines": _engine_options(ne, gens_by_line.get(key, [])),
                    })
                    n_variants += 1
            if not variants:
                continue
            variants.sort(key=lambda v: (v["tier"], v["name"] != line, -v["listings"], v["name"]))
            out_lines.append({
                "line": line, "segment": seg.get((make.lower(), line.lower()), "unknown"),
                "listings": int(len(ld)), "has_data": bool(len(ld) >= MIN_LISTINGS_FOR_DATA),
                "exterior_colors": _values(ld["exterior_color"], MAX_COLORS) or common_ext,
                "interior_colors": _values(ld["interior_color"], MAX_COLORS) or common_int,
                "variants": variants,
                "generations": gens_by_line.get(key, []),
            })
            n_lines += 1
        if not out_lines:
            continue
        slug = _slug(make)
        (FRONTEND_DIR / f"{slug}.json").write_text(
            json.dumps({"make": make, "lines": out_lines}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        index.append({"name": make, "slug": slug, "tier": tiers.get(make),
                      "has_data": any(l["has_data"] for l in out_lines), "lines": len(out_lines)})

    (FRONTEND_DIR / "index.json").write_text(json.dumps({"makes": index}, ensure_ascii=False, indent=1), encoding="utf-8")
    FAMILY_MAP_JSON.write_text(json.dumps(family_map, indent=1, ensure_ascii=False), encoding="utf-8")
    size = sum(p.stat().st_size for p in FRONTEND_DIR.glob("*.json")) / 1024
    print(f"[LOOKUP] {len(index)} makes ({sum(m['has_data'] for m in index)} with market data), "
          f"{n_lines} model lines, {n_variants} variants -> {FRONTEND_DIR} ({size:,.0f} KB total)")


if __name__ == "__main__":
    main(*sys.argv[1:2])
