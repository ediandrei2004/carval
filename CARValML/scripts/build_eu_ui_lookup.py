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
from src.data_sources import load_frame
from src.generations import load_generations, pinned_path
from src.engine_specs import load_fixed_engines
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
    e = load_fixed_engines()  # catalog engines with the source's typos repaired (src/engine_specs.py)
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


EEA_TABLE = ROOT / "data" / "processed" / "eea_engines.csv"
# Off until the user picks how the form should use the EU data (2026-11-11: the A5 review showed the raw table needed
# a sense check first, src/eea.py clean). True = re-date catalog engines and add missing ones (_apply_eea).
USE_EEA = True  # on since 2026-12-04 (user checked the A5's additions), rare engines behind "Other engine"
EEA_FIRST_YEAR = 2011  # the 2010 file has no power column
RARE_CAR_SHARE = 0.05      # an engine is common once it had 5% of its version level's registrations in some year
RARE_COUNTRY_RATIO = 0.4   # ... or, where only countries are known, 40% as many countries as the widest-sold engine
CORE_CAR_SHARE = 0.01      # a year counts as real sales (not leftover registrations) from 1% of registrations
CORE_COUNTRY_RATIO = 0.2   # ... or 20% as many countries as the widest-sold engine
CARRY_MIN_YEARS = 2        # an engine joins a later generation only with this many real-sales years in it
MATCH_LITERS = 0.15        # catalog and EU engine sizes this close are the same engine
MATCH_HP_SHARE = 0.02      # ... and powers this close (share of the higher power)
MATCH_HP_MIN = 3           # ... or this many HP
ELECTRIFIED = {"Electric", "Electric/Gasoline", "Electric/Diesel"}
FAMILY_OF_FUEL = {"Gasoline": "petrol", "Electric/Gasoline": "petrol", "LPG": "petrol", "CNG": "petrol",
                  "Ethanol": "petrol", "Diesel": "diesel", "Electric/Diesel": "diesel", "Electric": "electric"}


def _load_eea() -> pd.DataFrame:
    """EU new-car registrations per engine and year (src/eea.py build), or an empty table when not built."""
    if not USE_EEA:
        return pd.DataFrame()
    if not EEA_TABLE.exists():
        print("[LOOKUP] no EEA table (python -m src.eea build); engines keep the catalog's years")
        return pd.DataFrame()
    t = pd.read_csv(EEA_TABLE)
    # one registration in one country is as likely a typo as a car: an engine-year needs 2+ countries or 30+ cars
    t["strong"] = (t["countries"] >= 2) | (t["cars"].fillna(0) >= 30)
    # adding an engine the catalog lacks needs 2+ countries: one country sometimes files hundreds of cars with a
    # wrong size (2017: 426 "A5 2.0 petrol 378 HP" in one country, really S5/RS 5s)
    # and real volume: 2 countries with 2-3 cars a year is still a typo (a petrol "328I" filed as a 2.0 diesel 245 HP),
    # so 50+ cars where the files count them (2011-2018), 3+ countries where they don't (2019 on)
    t["solid"] = (t["countries"] >= 2) & np.where(t["cars"].notna(), t["cars"].fillna(0) >= 50, t["countries"] >= 3)
    t["family"] = t["fuel"].map(FAMILY_OF_FUEL)
    t["key"] = t["make"].str.lower() + "|" + t["line"].str.lower()
    return t


def _fuel_fits(catalog_fuel, eu_fuel) -> bool:
    """The EU files a mild hybrid as plain petrol or diesel, but "petrol/electric" is a real (plug-in) hybrid: so a
    catalog hybrid matches either, while a plain catalog engine never matches an EU hybrid (the new A5's 252 HP
    plug-in hybrid isn't the old 252 HP 45 TFSI)."""
    if catalog_fuel == eu_fuel:
        return True
    return (catalog_fuel, eu_fuel) in {("Electric/Gasoline", "Gasoline"), ("Electric/Diesel", "Diesel")}


def _same_engine(fuel_a, lit_a, hp_a, fuel_b, lit_b, hp_b) -> bool:
    """Fitting fuel (catalog a, EU b), size within MATCH_LITERS (electric has none), power within MATCH_HP_SHARE (at
    least MATCH_HP_MIN): the A5's 252 and 245 HP 45 TFSI stay two engines, and so do a Golf's 200 and 204 HP."""
    if not _fuel_fits(fuel_a, fuel_b) or abs(hp_a - hp_b) > max(MATCH_HP_MIN, MATCH_HP_SHARE * max(hp_a, hp_b)):
        return False
    return pd.isna(lit_a) or pd.isna(lit_b) or abs(lit_a - lit_b) <= MATCH_LITERS + 1e-6


def _generations_of(years: list[int], gens: list[dict], known: set, core: set | None = None) -> tuple[list[str], list[int]]:
    """The engine's generations and years, after the EU data has had its say.

    - An engine carries over into a later generation (the A5's 2.0 TDI 150 and 163 HP, from the 8T into the F5)
      only when it sold in real numbers (`core` years, see core_years) in CARRY_MIN_YEARS of that generation's years, two or more years after its own
      generations ended. The EU counts cars by first registration, and leftover new cars of an old generation are
      still being registered the year after it ends (2017 "8T" A5s with the 1.8 177 HP): those are not a carry-over
      (user's find, 2026-12-04: a 2017 A5 was offered 8T and F5 engines).
    - An engine only the EU data knows (no catalog generations) gets the generations of its core years, where a
      changeover year (2016: 8T and F5) counts only when no other core year settles it.
    - Years after the engine's last generation ended are dropped (those late registrations again)."""
    span = {g["code"]: (g["from"], g["to"] or YEAR_MAX) for g in gens}
    if not span:
        return sorted(known), years
    core = set(years) if core is None else core
    of = lambda y: {code for code, (a, b) in span.items() if a <= y <= b}
    out = {c for c in known if c in span}
    if not out:
        plain = [of(y) for y in sorted(core) if len(of(y)) == 1]
        out = set().union(*plain) if plain else set().union(*(of(y) for y in (core or years)))
    if out:
        last_end = max(span[c][1] for c in out)
        for code, (a, b) in sorted(span.items(), key=lambda kv: kv[1]):
            if code in out:
                continue
            later = [y for y in core if a <= y <= b and y >= last_end + 2]
            if len(later) >= CARRY_MIN_YEARS:
                out.add(code)
                last_end = max(last_end, b)
        years = [y for y in years if y <= last_end]
    return sorted(out | (set(known) - set(span))), years


def _apply_eea(variants: list[dict], eea: pd.DataFrame, line_engines: pd.DataFrame, gens: list[dict]) -> dict:
    """Correct each catalog engine's years with EU registrations, and add engines the catalog lacks.

    - Years the EU data covers well for this line (engines in 10+ country-registrations that year): an engine is
      offered exactly in the years it was registered. Other years keep the catalog's phases.
    - An engine only the EU data knows (the A5's facelift 45 TFSI at 245 HP) is added when it has 2+ strong years,
      or one year with 5+ countries or 200+ cars, under the version its names point to (A5 / S5 / RS 5) whose
      engines are closest in power. Its cylinder count comes from a catalog engine of the same size and fuel in
      this line, if there is one.
    - Hybrids and electric cars are left as the catalog has them: the EU records a hybrid's combustion engine power
      (a Golf GTE shows as its 1.4 TSI, about 150 HP) where the catalog lists system power (245 HP), and electric
      power ratings differ too. So they're neither re-dated, dropped nor added from EU data.
    - An engine is dropped only if no version of it is in the EU data at all, whatever its fuel tag: Mercedes
      files the E 53's mild hybrid as "petrol/electric", the catalog as petrol."""
    stats = {"years_changed": 0, "dropped": 0, "added": 0, "rare": 0}
    if eea.empty:
        return stats
    strong = eea[eea["strong"]]
    covered = set(eea.groupby("year")["countries"].sum().loc[lambda s: s >= 10].index)
    used = set()
    # how big each version level's market was per year, to tell common engines from rare ones (is_rare)
    by_tier = {t: g.groupby("year").agg(cars=("cars", lambda s: s.sum(min_count=1)), countries=("countries", "max"))
               for t, g in strong.groupby("tier")}
    by_all = strong.groupby("year").agg(cars=("cars", lambda s: s.sum(min_count=1)), countries=("countries", "max"))

    def is_rare(rows: pd.DataFrame, tier: int, years: list[int]) -> bool:
        """An engine is rare when it never reached RARE_CAR_SHARE of its version level's registrations in any year
        (where the files count cars, 2011-2018), nor RARE_COUNTRY_RATIO of the most widespread engine's countries
        (2019 on, countries only). Judged on its best year, so an engine launched mid-year isn't rare in its first
        year and common in its second. Rare engines sit behind the form's "Other engine" option (user, 2026-12-04):
        the A5's 1.4 petrol 150 HP was real, but sold in few markets, mostly in 2017.
        Engines offered before the EU files start (2011) are never judged: the A5's 3.2 V6 would be judged on 2011,
        its last year, alone."""
        if rows.empty or not years or min(years) < EEA_FIRST_YEAR:
            return False
        return not years_with_share(rows, tier, RARE_CAR_SHARE, RARE_COUNTRY_RATIO)

    def years_with_share(rows: pd.DataFrame, tier: int, car_share: float, country_ratio: float) -> set:
        """The years an engine reached car_share of its version level's registrations (where cars are counted),
        or country_ratio of the widest-sold engine's countries (2019 on). A year with no market figure counts."""
        market = by_tier.get(tier, by_all)
        out = set()
        for y, g in rows.groupby("year"):
            if y not in market.index:
                out.add(int(y))
                continue
            cars, total = g["cars"].sum(min_count=1), market.at[y, "cars"]
            if pd.notna(cars) and pd.notna(total) and total > 0:
                if cars / total >= car_share:
                    out.add(int(y))
            elif g["countries"].max() >= country_ratio * market.at[y, "countries"]:
                out.add(int(y))
        return out

    def core_years(rows: pd.DataFrame, tier: int) -> set:
        """Years an engine sold in real numbers, not a handful of leftover registrations: what a carry-over into
        the next generation needs (_generations_of)."""
        return years_with_share(rows, tier, CORE_CAR_SHARE, CORE_COUNTRY_RATIO)

    # each EU row belongs to the closest-sized catalog engine it fits: the size tolerance (0.15 L) is for marketing
    # sizes, and without this an old 1.9 TDI 150 HP took every 2.0 TDI 150 HP registration up to 2025 (and with
    # them the Golf Mk7/Mk8 and Passat B8/B9 generations; found 2026-12-04)
    cat_engines = [e for v in variants for e in v["engines"] if e["fuel"] not in ELECTRIFIED and pd.notna(e["liters"])]
    closest = {}
    for idx, f, fm, l, h in zip(strong.index, strong["fuel"], strong["family"], strong["liters"], strong["hp"]):
        if pd.isna(l):
            continue
        diffs = [abs(e["liters"] - l) for e in cat_engines
                 if _same_engine(FAMILY_OF_FUEL.get(e["fuel"]), e["liters"], e["hp"], fm, l, h)]
        if diffs:
            closest[idx] = min(diffs)

    def matching(e, strict: bool) -> pd.DataFrame:
        if strong.empty:
            return strong
        fam = FAMILY_OF_FUEL.get(e["fuel"])
        mask = np.array([(_same_engine(e["fuel"], e["liters"], e["hp"], f, l, h) if strict
                          else _same_engine(fam, e["liters"], e["hp"], fm, l, h))
                         and (pd.isna(e["liters"]) or idx not in closest or abs(e["liters"] - l) <= closest[idx] + 1e-6)
                         for idx, f, fm, l, h in zip(strong.index, strong["fuel"], strong["family"], strong["liters"],
                                                     strong["hp"])],
                        dtype=bool)
        return strong.loc[mask]

    for v in variants:
        kept = []
        for e in v["engines"]:
            if e["fuel"] in ELECTRIFIED:
                # untouched, but a mild hybrid's EU rows (filed as plain diesel, same power) are its own, not a new engine
                used.update(matching(e, strict=False).index)
                kept.append(e)
                continue
            hits = matching(e, strict=True)
            if hits.empty:
                hits = matching(e, strict=False)
            used.update(hits.index)
            seen = set(hits["year"]) & set(range(YEAR_MIN, YEAR_MAX + 1))
            years = sorted({y for y in e["years"] if y not in covered or y < EEA_FIRST_YEAR} | seen)
            egens = e["gens"]
            if gens and years:
                core = core_years(hits, v["tier"]) | {y for y in years if y not in seen}
                egens, years = _generations_of(years, gens, set(e["gens"]), core)
            if years != e["years"]:
                stats["years_changed"] += 1
            if not years:
                stats["dropped"] += 1
                continue
            kept.append({**e, "years": years, "from": years[0], "to": years[-1], "eu": bool(seen), "gens": egens,
                         **({"rare": True} if is_rare(hits, v["tier"], years) else {})})
        v["engines"] = kept
    extra = strong.drop(index=list(used))
    extra = extra[~extra["fuel"].isin(ELECTRIFIED) & extra["solid"]]
    if extra.empty:
        return stats

    def home(tier: int, hp: int) -> dict:
        """The version of that level whose engines are closest in power (a Macan Turbo's 3.6 petrol belongs to
        "Macan Turbo", not "Macan Turbo Electric"); the base version when that level has none."""
        same_tier = [v for v in variants if v["tier"] == tier] or [v for v in variants if v["tier"] == 0] or variants
        return min(same_tier, key=lambda v: (min((abs(e["hp"] - hp) for e in v["engines"]
                                                  if e["fuel"] not in ELECTRIFIED), default=10_000), -v["listings"]))
    # one EEA engine is sometimes reported 1 kW apart; those rows are the same engine
    extra = extra.sort_values(["fuel", "liters", "hp"])
    groups, current = [], []
    for r in extra.itertuples():
        if current and not (r.fuel == current[-1].fuel and abs(r.hp - current[-1].hp) <= 2
                            and (pd.isna(r.liters) == pd.isna(current[-1].liters))
                            and (pd.isna(r.liters) or abs(r.liters - current[-1].liters) <= 0.1)):
            groups.append(current)
            current = []
        current.append(r)
    if current:
        groups.append(current)
    for g in groups:
        rows = pd.DataFrame(g)
        per_year = rows.groupby("year").agg(countries=("countries", "max"), cars=("cars", "max"))
        if not (len(per_year) >= 2 or (per_year["countries"] >= 5).any() or (per_year["cars"].fillna(0) >= 200).any()):
            continue
        top = rows.sort_values("countries", ascending=False).iloc[0]
        hp, liters, fuel = int(rows.groupby("hp")["countries"].sum().idxmax()), top["liters"], top["fuel"]
        tier = int(rows.groupby("tier")["countries"].sum().idxmax())
        v = home(tier, hp)
        same = line_engines[(line_engines["fuel"].map(FAMILY_OF_FUEL) == top["family"])
                            & ((line_engines["liters"] - liters).abs() <= 0.05)]
        cyl = same["cylinders"].mode().iat[0] if not same.empty and same["cylinders"].notna().any() else np.nan
        label = _engine_label(liters, cyl, fuel, hp)
        if any(e["label"] == label for e in v["engines"]):
            continue
        years = sorted(int(y) for y in per_year.index if YEAR_MIN <= y <= YEAR_MAX)
        if not years:
            continue
        egens, years = _generations_of(years, gens, set(), core_years(rows, v["tier"]) & set(years))
        if not years:
            continue
        v["engines"].append({"label": label, "fuel": fuel, "hp": hp, "liters": None if pd.isna(liters) else float(liters),
                             "years": years, "from": years[0], "to": years[-1], "gens": egens, "eu": True,
                             "source": "eu", **({"rare": True} if is_rare(rows, v["tier"], years) else {})})
        stats["added"] += 1
    for v in variants:
        v["engines"].sort(key=lambda e: (e["hp"], e["liters"] or 0))
    return stats


def _shapes(ld: pd.DataFrame) -> dict:
    """{"estate": [2012, 2013, ...]}: the shapes this line was sold in, by registration year (eu_v10+). A shape counts
    in a year with 3+ ads and 3% of that year's known shapes, or right next to such a year. {} for one-shape lines."""
    if "shape" not in ld.columns:
        return {}
    known = ld[ld["shape"] != "unknown"]
    n = known.groupby(["year", "shape"]).size().unstack(fill_value=0)
    if n.empty:
        return {}
    real = (n >= 3) & n.div(n.sum(axis=1), axis=0).ge(0.03)
    out = {}
    for shape in real.columns:
        years = {int(y) + d for y in real.index[real[shape]] for d in (-1, 0, 1)}
        years &= set(int(y) for y in ld["year"].unique())
        if years:
            out[shape] = sorted(years)
    return out if len(out) > 1 else {}


def main(config_name: str = "eu_v7") -> None:
    cfg = CONFIGS[config_name]
    print(f"[LOOKUP] loading the {config_name} training listings + taxonomy (takes a minute) ...")
    df = load_frame(cfg)        # the rows the model trained on, after its cleaning
    df = df[df["model_line"].notna() & (df["model_line"] != "unknown")]
    df["key"] = df["manufacturer"].str.lower() + "|" + df["model_line"].str.lower()
    eng = _catalog_engines()
    eea = _load_eea()
    eea_by_key = {k: g for k, g in eea.groupby("key")} if not eea.empty else {}
    eea_stats = {"lines": 0, "years_changed": 0, "dropped": 0, "added": 0, "rare": 0}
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

    # everything is written only after the whole build has worked, so a crash never leaves the form without data
    outputs = {}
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
            if key in eea_by_key:
                st = _apply_eea(variants, eea_by_key[key], le, gens_by_line.get(key, []))
                eea_stats["lines"] += 1
                for k, n in st.items():
                    eea_stats[k] += n
                eea_stats["rare"] += sum(bool(e.get("rare")) for v in variants for e in v["engines"])
            variants.sort(key=lambda v: (v["tier"], v["name"] != line, -v["listings"], v["name"]))
            out_lines.append({
                "line": line, "segment": seg.get((make.lower(), line.lower()), "unknown"),
                "listings": int(len(ld)), "has_data": bool(len(ld) >= MIN_LISTINGS_FOR_DATA),
                "exterior_colors": _values(ld["exterior_color"], MAX_COLORS) or common_ext,
                "interior_colors": _values(ld["interior_color"], MAX_COLORS) or common_int,
                "shapes": _shapes(ld),
                "variants": variants,
                "generations": gens_by_line.get(key, []),
            })
            n_lines += 1
        if not out_lines:
            continue
        slug = _slug(make)
        outputs[f"{slug}.json"] = json.dumps({"make": make, "lines": out_lines}, ensure_ascii=False, separators=(",", ":"))
        index.append({"name": make, "slug": slug, "tier": tiers.get(make),
                      "has_data": any(l["has_data"] for l in out_lines), "lines": len(out_lines)})

    outputs["index.json"] = json.dumps({"makes": index}, ensure_ascii=False, indent=1)
    FRONTEND_DIR.mkdir(parents=True, exist_ok=True)
    for old in FRONTEND_DIR.glob("*.json"):
        old.unlink()
    for name, text in outputs.items():
        (FRONTEND_DIR / name).write_text(text, encoding="utf-8")
    FAMILY_MAP_JSON.write_text(json.dumps(family_map, indent=1, ensure_ascii=False), encoding="utf-8")
    if eea_stats["lines"]:
        print(f"[LOOKUP] EU registrations used for {eea_stats['lines']} lines: years corrected on "
              f"{eea_stats['years_changed']} engines, {eea_stats['dropped']} never registered in the EU dropped, "
              f"{eea_stats['added']} missing engines added, {eea_stats['rare']} marked rare")
    size = sum(p.stat().st_size for p in FRONTEND_DIR.glob("*.json")) / 1024
    print(f"[LOOKUP] {len(index)} makes ({sum(m['has_data'] for m in index)} with market data), "
          f"{n_lines} model lines, {n_variants} variants -> {FRONTEND_DIR} ({size:,.0f} KB total)")
    # the site search bar's index is built from the files just written
    from build_search_index import main as build_search_index
    build_search_index()


if __name__ == "__main__":
    main(*sys.argv[1:2])
