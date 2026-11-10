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
                        drivetrains, engines: [ { label, fuel, hp, liters, years, from, to, gens } ] } ] } ] }
      (years = every model year the engine was offered, gaps kept; from/to = the first and last of them)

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
    "Liquefied Petroleum Gas (LPG)": "LPG", "Natural Gas": "CNG", "Ethanol": "Ethanol",
}
FUEL_WORD = {"Gasoline": "petrol", "Diesel": "diesel", "Electric": "electric",
             "Electric/Gasoline": "petrol hybrid", "Electric/Diesel": "diesel hybrid", "LPG": "LPG",
             "CNG": "natural gas", "Ethanol": "ethanol"}
FUEL_FAMILY = {"Gasoline": "petrol", "Hybrid Gasoline": "petrol", "Mild Hybrid": "petrol", "Hybrid": "petrol",
               "Plug-in Hybrid": "petrol", "Liquefied Petroleum Gas (LPG)": "petrol", "Natural Gas": "petrol",
               "Ethanol": "petrol", "Diesel": "diesel", "Mild Hybrid Diesel": "diesel", "Hybrid Diesel": "diesel",
               "Electric": "electric"}

# what a catalog label says about the engine itself: "2.9L V6 TFSI quattro tiptronic 8AT AWD (450 HP)"
LABEL_SIZE = re.compile(r"(\d{1,2}\.\d)\s*(?:L|i|d)(?![a-z])", re.IGNORECASE)  # "2.9L", "3.0i", "2.0d"
LABEL_CYL = re.compile(r"(?<![A-Za-z0-9])(?:V|W|VR|I)(\d{1,2})(?![0-9])")
# gearbox, drive and power words, removed to get the engine's own name ("340i", "2.0l tdi", "35 tfsi")
LABEL_NOISE = re.compile(
    r"\(.*?\)|(?<![A-Za-z0-9])(?:\d{1,2}\s*-?\s*(?:MT|AT|speed)|CVT|DCT|DSG|S[ -]?tronic|ti?p?t?ronic|steptronic|PDK|"
    r"quattro|xDrive|sDrive|4MOTION|4MATIC\+?|4x4|AWD|FWD|RWD|4WD|2WD)(?![A-Za-z0-9])",
    re.IGNORECASE)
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


def _majority(values: pd.Series):
    """The value most rows agree on, or None when there's no clear winner (a tie, or nothing known)."""
    counts = values.dropna().value_counts()
    if counts.empty or (len(counts) > 1 and counts.iat[0] == counts.iat[1]):
        return None
    return counts.index[0]


def _fix_engine_specs(e: pd.DataFrame) -> pd.DataFrame:
    """Repair the catalog source's typos in engine size, cylinders and fuel.

    The label is trusted over the stored numbers: the RS 5's "2.9L V6" is stored as 2,984 cc (3.0), and a Passat
    "2.0L TDI (170 HP)" as 1,598 cc, which made a fake 1.6 diesel. Without a size or cylinder count in the label
    ("340i", "35 TSFI"), rows of the same engine name and power vote, inside the same line and phase only; a dead
    tie goes to about 0.5 L per cylinder (the 340i is stored as both 1,998 and 2,998 cc). A fuel family (petrol /
    diesel / electric) that disagrees with a clear majority of the same engine is replaced too (a "2.8L V6" Passat
    stored as diesel). Labels that are wrong themselves (the catalog calls the S 600 a "V8") aren't caught."""
    e = e.copy()
    label = e["label"].fillna("")
    e["engine_name"] = label.str.replace(LABEL_NOISE, " ", regex=True).str.split().str.join(" ").str.lower()
    e["hp_r"] = e["power_hp"].round()
    label_liters = label.str.extract(LABEL_SIZE, expand=False).astype(float)
    # a name with the size in it ("3.0l tfsi") is specific enough to vote across lines and years, but a bare badge
    # only votes inside its own line and phase: BMW reused badges, so a 2005 330i (3.0 six) would be outvoted by the
    # G20 330i (2.0 four), and a C-Class "200 CDI" (2.1) by other Mercedes lines' rows stored as 1.8
    e["vote_era"] = (e["model_line"] + "|" + e["phase_start"].astype(str)).where(label_liters.isna(), "")
    group = [e["make"], e["engine_name"], e["hp_r"], e["vote_era"]]
    # a fuel tie goes to the same engine name anywhere in the make: a 1988 Passat "2.8L V6" is stored once as petrol
    # and once as diesel, and every other 2.8L V6 VW is petrol. Fuel words don't change across eras the way
    # cylinder counts behind a badge do, so only fuel uses this.
    wider = [e["make"], e["engine_name"]]

    stored_liters = (e["displacement_cc"] / 1000).round(1)
    # cylinders first, so a size tie can lean on the label's "V6"
    label_cyl = label.str.extract(LABEL_CYL, expand=False).astype(float)
    e["cylinders"] = label_cyl.fillna(e["cylinders"].groupby(group).transform(_majority)).fillna(e["cylinders"])

    def size_vote(sub: pd.DataFrame) -> pd.Series:
        # a dead tie (the catalog's only four 340i rows: two say 2.0, two 3.0) goes to the size closest to
        # 0.5 L per cylinder, which is what modern engines have
        counts = sub["liters"].value_counts()
        if counts.empty:
            return pd.Series(np.nan, index=sub.index)
        top = list(counts[counts == counts.iat[0]].index)
        cyl = sub["cylinders"].mode()
        best = top[0] if len(top) == 1 or cyl.empty else min(top, key=lambda l: abs(l / cyl.iat[0] - 0.5))
        return pd.Series(best, index=sub.index)

    sizes = pd.DataFrame({"liters": stored_liters, "cylinders": e["cylinders"]})
    voted_size = sizes.groupby(group, group_keys=False)[["liters", "cylinders"]].apply(size_vote)
    e["liters"] = label_liters.fillna(voted_size).fillna(stored_liters)

    family = e["fuel_type"].map(FUEL_FAMILY)
    voted_family = family.groupby(group).transform(_majority).fillna(family.groupby(wider).transform(_majority))
    wrong = family.notna() & voted_family.notna() & (family != voted_family)
    def share(s: pd.Series) -> float:
        return s.value_counts(normalize=True).iat[0] if s.notna().any() else 0.0

    tied = family.groupby(group).transform(_majority).isna()
    clear = family.groupby(group).transform(share).where(~tied, family.groupby(wider).transform(share)) >= 2 / 3
    fix = wrong & clear
    if fix.any():
        usual = e.groupby(wider)["fuel_type"].transform(lambda s: s.value_counts().index[0] if s.notna().any() else None)
        usual_fuel = e.groupby(group)["fuel_type"].transform(lambda s: s.value_counts().index[0] if s.notna().any() else None)
        usual_fuel = usual_fuel.where(~tied, usual)
        e.loc[fix, "fuel_type"] = usual_fuel[fix]
    e.attrs["fixed"] = {"size": int(((e["liters"] - stored_liters).abs() >= 0.05).sum()),
                        "cylinders": int((e["cylinders"] != e["cylinders_raw"]).sum()) if "cylinders_raw" in e else None,
                        "fuel": int(fix.sum())}
    return e.drop(columns=["hp_r", "vote_era"])


def _catalog_engines() -> pd.DataFrame:
    e = pd.read_csv(REF_DIR / "catalog" / "engines.csv")
    ph = pd.read_csv(REF_DIR / "catalog" / "phases.csv", usecols=["make", "model_line", "phase_start", "phase_end"])
    e = e.merge(ph, on=["make", "model_line", "phase_start"], how="left")
    e = e[e["power_hp"].between(30, 2000)]
    e["cylinders_raw"] = e["cylinders"]
    e = _fix_engine_specs(e)
    fixed = e.attrs["fixed"]
    print(f"[LOOKUP] catalog engine rows repaired: size {fixed['size']}, cylinders {fixed['cylinders']}, fuel {fixed['fuel']}")
    e["fuel"] = e["fuel_type"].map(FUEL_MAP)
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
    """One option per distinct engine, with the exact years it was offered and the real generations it was offered
    in (an engine can carry over: the A5's 2.0 TDI 190 hp was in the facelifted 8T and in the F5).

    Years are the union of the catalog phases the engine appears in, never one span from first to last year: the
    A4's 2.0 petrol 150 HP existed in 2001-2007 and again from 2019, and a span would offer it in 2010 too.
    Engines are never merged by power either (user, 2026-11-10): the A5's 45 TFSI was 252 HP before the facelift
    and 245 HP after, and someone with the facelift has to find their own engine."""
    if eng.empty:
        return []
    eng = eng.assign(hp=eng["power_hp"].round(),
                     gen=[_phase_generation(int(s), gens or []) for s in eng["phase_start"]])
    merged = {}
    for r in eng.sort_values(["hp", "liters"]).itertuples():
        fuel = r.fuel if isinstance(r.fuel, str) else None
        label = _engine_label(r.liters, r.cylinders, fuel, r.hp)
        m = merged.setdefault(label, {"label": label, "fuel": fuel, "hp": int(r.hp),
                                      "liters": None if pd.isna(r.liters) else float(r.liters),
                                      "years": set(), "gens": set()})
        m["years"].update(range(int(r.year_from), int(r.year_to) + 1))
        if isinstance(r.gen, str):
            m["gens"].add(r.gen)
    out = []
    for m in merged.values():
        years = sorted(m["years"])
        out.append({**m, "years": years, "from": years[0], "to": years[-1], "gens": sorted(m["gens"])})
    return out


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
