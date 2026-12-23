"""
Car catalog: what each car IS (make → model line → dated phases → engines),
independent of any price dataset. Listings get linked to it so the model
learns from the car's description instead of just its name.

Source: gor3a/vehicle-makes-models v1.0.2 (ODbL 1.0, compiled from public specs
on autoevolution.com). Downloaded to data/raw/ (gitignored); this script turns it
into clean CSVs under data/reference/catalog/.

Scope: brands in data/reference/eu_makes.csv; models/phases active 1990+;
nothing starting in 2026 (no price history yet).

Source quirks handled here:
  - body styles listed as separate models ("Golf Variant", "C-Klasse T-Modell")
    and as separate phases ("Golf 3 Doors (2012)" / "Golf 5 Doors (2012)")
  - performance versions listed as separate models ("M3", "911 Turbo S", "Golf R")
  - Mercedes naming mixes German/English and has a separate "Mercedes-AMG" make
  - "generations" are facelift phases (A8 2010 and A8 2013 are both D4)
  - some power_hp values disagree with the "(NNN HP)" in the engine label

Usage:
    python -m src.catalog        -> data/reference/catalog/*.csv
"""
from pathlib import Path
import re
import sqlite3
import urllib.request

import numpy as np
import pandas as pd

from .taxonomy import line_and_variant, segment_lookup, segment_of, REF_DIR

SOURCE_URL = "https://github.com/gor3a/vehicle-makes-models/releases/download/v1.0.2/vehicles.sqlite"
RAW_PATH = Path(__file__).resolve().parents[1] / "data" / "raw" / "vehicle-makes-models" / "vehicles.sqlite"
OUT_DIR = REF_DIR / "catalog"
YEAR_MIN, YEAR_MAX_START = 1990, 2025

# body styles / body variants of the same model line (stripped from names)
_BODY = [
    r"sports tourer", r"sport tourer", r"country tourer", r"cross country", r"shooting brake",
    r"t-modell", r"twin top", r"3 doors", r"5 doors", r"\d-door", r"extra cab", r"pick-?up",
    r"avant", r"variant", r"touring", r"sportback", r"cabriolet", r"cabrio", r"convertible",
    r"coup[eé]", r"sedan", r"saloon", r"limousine", r"estate", r"wagon", r"kombi", r"caravan",
    r"sw", r"break", r"weekend", r"station", r"allroad", r"allstreet", r"alltrack", r"hatchback",
    r"liftback", r"roadster", r"kurz", r"lang", r"gtc", r"van", r"stepway", r"living", r"trekking",
    r"urban", r"city cross", r"suv", r"and predecessors", r"tourer", r"mcv", r"xmod",
    r"combi", r"scout", r"spaceback", r"4x4",
]
_BODY_RE = re.compile(r"\b(" + "|".join(_BODY) + r")\b", re.IGNORECASE)
# performance / version words: removed from the line name, kept for tier detection
_VERSION_WORDS = {"gti", "gtd", "gte", "gtx", "rs", "rs2", "opc", "gsi", "vxr", "st", "cupra", "amg",
                  "quadrifoglio", "verde", "veloce", "abarth", "nismo", "n", "r", "type", "/", "s", "plus",
                  "bluegt", "gli", "fr", "bocanegra", "sc", "x-perience"}


def download_source(path: Path = RAW_PATH) -> Path:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        print(f"[catalog] downloading {SOURCE_URL}")
        urllib.request.urlretrieve(SOURCE_URL, path)
    return path


def _clean(name: str) -> str:
    # some sources repeat the make in the model name ("MERCEDES BENZ C-Klasse", "SKODA Octavia")
    n = re.sub(r"^(MERCEDES BENZ|SKODA|ŠKODA|CITROEN|CITROËN)\s+", "", name.strip(), flags=re.IGNORECASE)
    n = re.sub(r"[- ]?(klasse|class)\b", "-Class", n, flags=re.IGNORECASE)
    n = re.sub(r"-+\s*-*Class", "-Class", n.replace("CLASS", "Class"))
    stripped = re.sub(r"\s+", " ", _BODY_RE.sub(" ", n)).strip(" /")
    return stripped or n          # a model literally named "Coupe" or "Cabriolet" keeps its name


def _strip_versions(tokens: list) -> list:
    """Drop trailing version words ('Golf R' → 'Golf'), keeping at least one token."""
    out = list(tokens)
    while len(out) > 1 and out[-1].lower() in _VERSION_WORDS:
        out.pop()
    while len(out) > 1 and out[-1].lower() == "type":
        out.pop()
    return out


_MB_FAMILY = {"CLA-Class": "CLA", "CLS-Class": "CLS", "CLE-Class": "CLE", "GLA-Class": "GLA",
              "GLB-Class": "GLB", "GLC-Class": "GLC", "GLE-Class": "GLE", "GLS-Class": "GLS",
              "GLK-Class": "GLK", "GL-Class": "GL", "SL-Class": "SL", "SLC-Class": "SLC",
              "SLK-Class": "SLK", "CL-Class": "CL", "CLK-Class": "CLK", "GT": "AMG GT", "ONE": "AMG ONE",
              "G": "G-Class"}


# "International / other-market" names: keep the European one
_ALIAS_EU = {
    "Escudo / Grand Vitara": "Grand Vitara", "Escudo / Vitara": "Vitara", "Aerio / Liana": "Liana",
    "Contour/Mondeo": "Mondeo", "Nubira / Lacetti": "Lacetti", "Rodeo / D-Max": "D-Max", "i800 / H-1": "H-1",
    "Cherokee/Liberty": "Cherokee", "Cerato/Forte": "Cerato", "Prius v/Prius+": "Prius+",
    "Leon FR / Topsport": "Leon", "3 MPS / MAZDASPEED 3": "3 MPS",
}


def _eu_name(source_model: str) -> str:
    if source_model in _ALIAS_EU:
        return _ALIAS_EU[source_model]
    if " / " in source_model:                       # "Jazz / Fit" → "Jazz" (first = European name)
        return source_model.split(" / ")[0]
    return source_model                             # "F40/F50/Enzo", "4/4", "1310/1410" stay


def map_model(make: str, source_model: str) -> tuple[str, str, str]:
    """source model name → (model_line, model token for the badge rules, extra text)."""
    clean = _clean(_eu_name(source_model))
    tokens = clean.split() or [source_model]

    if make == "Mercedes-Benz":
        if tokens[0] == "Maybach" and len(tokens) > 1:
            tokens = tokens[1:]                       # "Maybach EQS SUV" → EQS SUV line
        first = tokens[0]
        if first == "EQE" and "SUV" in source_model.upper():
            return "EQE SUV", first, clean
        if first == "EQS" and "SUV" in source_model.upper():
            return "EQS SUV", first, clean
        return _MB_FAMILY.get(first, first), first, clean

    if make == "Porsche":
        if clean.startswith("Speedster"):
            return "911", "911", clean + " speedster"
        if clean.startswith("Carrera GT"):
            return "Carrera GT", "Carrera GT", clean
        if clean.startswith("918"):
            return "918", "918", clean
        first = tokens[0]
        model_tok = {"Boxster": "718", "Cayman": "718"}.get(first, first)
        line, _ = line_and_variant(make, model_tok, " ".join(tokens[1:]))
        return line, model_tok, clean

    if make == "BMW":
        if clean.startswith("1 Series M"):
            return "1 Series", "1er M Coupé", clean
        hit = re.match(r"^(\d Series (?:Active|Gran) Tourer)", source_model)
        if hit:
            return hit.group(1), clean, clean             # MPVs: their own lines
        if re.match(r"^\d Series", clean):
            return " ".join(tokens[:2]), " ".join(tokens[:2]), clean
        hit = re.match(r"^(M\d|X\d M|iX M|XM|Z\d|X\d|i\d|iX\d?)\b", clean)
        model_tok = hit.group(1) if hit else tokens[0]
        if model_tok == "iX M":
            return "iX", "iX", clean
        line, _ = line_and_variant(make, model_tok, clean)
        return line, model_tok, clean

    if make == "Audi":
        audi = re.sub(r"^RS (\d)", r"RS\1", clean)
        audi_tokens = audi.split()
        model_tok = audi_tokens[0]
        if len(audi_tokens) > 1 and audi_tokens[1] in {"Q3", "Q8", "e-tron"}:
            model_tok = " ".join(audi_tokens[:2])               # "RS Q8", "Q8 e-tron"
            if model_tok == "RS e-tron":
                model_tok = "RS e-tron GT"
        if audi.startswith("e-tron GT"):
            model_tok = "e-tron GT"
        line, _ = line_and_variant(make, model_tok, audi)
        line = {"Q4": "Q4 e-tron", "Q6": "Q6 e-tron"}.get(line, line)   # same cars, two names
        return line.rstrip("/"), model_tok, clean

    if make == "Toyota" and tokens[0] == "GR" and len(tokens) > 1:
        rest = tokens[1]
        return {"86": "GT 86"}.get(rest, rest), rest, clean + " gr"

    if make == "Volkswagen" and clean.lower() in {"cross up!", "e-up!"}:
        return "up!", "up!", clean
    if make == "Tesla" and tokens[0] == "Model" and len(tokens) > 1:
        return " ".join(tokens[:2]), " ".join(tokens[:2]), clean    # the "S" in Model S is no badge
    if make == "Suzuki" and source_model.startswith("Wagon R"):
        return "Wagon R+", "Wagon R+", clean                         # "Wagon" isn't a body style here
    if make == "smart" and re.fullmatch(r"#?\d", source_model.strip()):
        return "#" + source_model.strip().lstrip("#"), source_model, clean   # source drops the "#"
    base = " ".join(_strip_versions(tokens)).rstrip("/")
    if make == "Honda":
        base = re.sub(r"\s+Type[- ]R$", "", base)  # "Civic Type R" / "Civic Type-R" → Civic
    line, _ = line_and_variant(make, base, clean)
    return line, base, clean


_MB_COMPACT = {"A-Class", "CLA", "GLA", "GLB"}


def _amg_number(line: str, label: str, hp: float, cyl: float) -> tuple[int, str]:
    """AMG level from the engine itself: (tier, badge number)."""
    hit = re.search(r"\b(35|43|45|53|55|63|65)\b", label)
    if hit:
        n = int(hit.group(1))
        return (2 if n in {45, 55, 63, 65} else 1), str(n)
    hp = 0 if pd.isna(hp) else hp
    cyl = 0 if pd.isna(cyl) else cyl
    if line in _MB_COMPACT:
        return (2, "45") if hp >= 355 else (1, "35")
    if cyl >= 12:
        return 2, "65"
    if cyl >= 8 or hp >= 450:
        return 2, "63"
    return 1, ("53" if hp >= 420 else "43")


def engine_variant(make, source_make, source_model, clean_model, line, model_tok, label, hp, cyl):
    """(variant name, variant tier) for one catalog engine.
    The variant identity lives in the source model ("S5", "RS 5", "M3",
    "911 Turbo S", make "Mercedes-AMG"), not in the engine label."""
    label = str(label)
    if line in {"918", "Carrera GT"}:
        return line, 3
    if make == "Audi" and str(source_model).strip().lower() == "a1 quattro":
        return "A1 quattro", 3                          # 2012, 333 built
    if make == "Mercedes-Benz":
        amg = (source_make == "Mercedes-AMG" or "AMG" in source_model.upper() or re.search(r"\bAMG\b", label)
               # AMGs listed under plain entries (C 63 under "C-Klasse T-Modell"): 450+ hp outside
               # the lines where non-AMG cars also exceed it (S 580, S 600, GLS 580, Maybach)
               or (not pd.isna(hp) and hp >= 450 and line not in {"S-Class", "GLS", "CL", "Pullman"}))
        if not amg:
            return line, 0
        if re.search(r"black series", f"{source_model} {label}", re.I):
            return f"{line} AMG Black Series", 3
        tier, num = _amg_number(line, label, hp, cyl)
        base = line.replace("-Class", "")
        return (f"AMG GT {num}" if line == "AMG GT" else f"{base} {num} AMG"), tier
    tier = line_and_variant(make, model_tok, f"{clean_model} {label}")[1]
    name = re.sub(r"\s+", " ", clean_model).strip()
    if make == "BMW" and tier < 2:
        # M Performance: an M + 2-3 digit code in the label (M135i, M340i, M50d);
        # plain 135i / 335i without the M stay base
        hit = re.search(r"\b(M\d{2,3}[id]?)\b", label)
        if hit:
            return hit.group(1), 1
    if make == "Volkswagen" and "/" in name:
        hit = re.search(r"\b(GTI|GTD|GTE)\b", label, re.I)   # "Golf GTI / GTD / GTE" → the actual one
        name = f"{line} {hit.group(1).upper()}" if hit else f"{line} GTI/GTD/GTE"
    if name.lower() in {line.lower(), ""} or tier == 0 and not re.search(r"\d", name.replace(line, "")):
        name = line
    return name, tier


def _chassis(names) -> str:
    codes = set()
    for n in names:
        for c in re.findall(r"\(([A-Z][A-Z0-9/ ]{0,8})\)", str(n)):
            if not re.fullmatch(r"\d{4}", c):
                codes.add(c.strip())
    return ", ".join(sorted(codes))


def build():
    src = download_source()
    con = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
    scope = pd.read_csv(REF_DIR / "eu_makes.csv")
    make_map = dict(zip(scope["source_make"], scope["make"]))

    gens = pd.read_sql("""
        select k.name as source_make, m.name as source_model, g.id as gen_id, g.name as gen_name,
               g.year_start, g.year_end
        from generations g join models m on m.id = g.model_id join makes k on k.id = m.make_id""", con)
    eng = pd.read_sql("""select id as engine_id, generation_id as gen_id, label, fuel_type, cylinders,
                                displacement_cc, power_hp, torque_nm, transmission, drivetrain,
                                length_mm, width_mm, height_mm, curb_weight_kg from engines""", con)
    # a few source values are garbage (a 5 mm car, a 119 km car): keep plausible ranges only
    for col, lo, hi in [("length_mm", 2300, 6500), ("width_mm", 1300, 2600),
                        ("height_mm", 900, 3200), ("curb_weight_kg", 400, 4500)]:
        eng[col] = eng[col].where(eng[col].between(lo, hi))

    g = gens[gens["source_make"].isin(make_map)].copy()
    g["make"] = g["source_make"].map(make_map)
    g = g[g["year_start"].notna() & (g["year_start"] <= YEAR_MAX_START)
          & (g["year_end"].isna() | (g["year_end"] >= YEAR_MIN))]
    g["year_start"] = g["year_start"].astype(int)

    mapped = {k: map_model(*k) for k in set(zip(g["make"], g["source_model"]))}
    g["model_line"] = [mapped[k][0] for k in zip(g["make"], g["source_model"])]
    g["model_tok"] = [mapped[k][1] for k in zip(g["make"], g["source_model"])]
    g["clean_model"] = [mapped[k][2] for k in zip(g["make"], g["source_model"])]
    # the source files every Tucson under "ix35 / Tucson"; Europe only called it ix35 in 2009-2015
    tucson = (g["make"] == "Hyundai") & (g["model_line"] == "ix35") & ~g["year_start"].between(2009, 2014)
    g.loc[tucson, ["model_line", "model_tok"]] = "Tucson"

    # engines: label "(NNN HP)" wins over a disagreeing power_hp field
    e = eng.merge(g[["gen_id", "source_make", "source_model", "make", "model_line", "model_tok",
                     "clean_model", "year_start"]], on="gen_id")
    label_hp = e["label"].str.extract(r"\((\d{2,4})\s*HP\)", flags=re.IGNORECASE)[0].astype(float)
    e["hp_mismatch"] = label_hp.notna() & e["power_hp"].notna() & (label_hp != e["power_hp"])
    e["power_hp"] = label_hp.fillna(e["power_hp"])
    vt = [engine_variant(*r) for r in zip(e["make"], e["source_make"], e["source_model"], e["clean_model"],
                                           e["model_line"], e["model_tok"], e["label"], e["power_hp"], e["cylinders"])]
    e["variant"] = [v[0] for v in vt]
    e["variant_tier"] = [v[1] for v in vt]
    e["variant_level"] = e["variant_tier"].map({0: "base", 1: "sport", 2: "performance", 3: "halo"})
    e = e.drop_duplicates(subset=["make", "model_line", "variant", "year_start", "label", "power_hp"])

    # phases: one row per (make, line, start year); body-style duplicates merge
    ph = (g.groupby(["make", "model_line", "year_start"])
            .agg(year_end=("year_end", "max"), source_names=("gen_name", lambda s: " | ".join(sorted(set(s)))),
                 chassis=("gen_name", _chassis))
            .reset_index())
    ph_eng = (e.groupby(["make", "model_line", "year_start"])
                .agg(engines=("label", "size"), hp_min=("power_hp", "min"), hp_max=("power_hp", "max"))
                .reset_index())
    ph = ph.merge(ph_eng, on=["make", "model_line", "year_start"], how="left")
    ph["engines"] = ph["engines"].fillna(0).astype(int)
    ph = ph.rename(columns={"year_start": "phase_start", "year_end": "phase_end"})

    # hand-maintained additions for models/phases the source lacks (A6 e-tron, Sprinter, BYD ...)
    add_path = REF_DIR / "catalog_additions.csv"
    if add_path.exists():
        add = pd.read_csv(add_path)
        have = set(zip(ph["make"], ph["model_line"], ph["phase_start"]))
        add = add[[(m, l, s) not in have for m, l, s in zip(add["make"], add["model_line"], add["phase_start"])]]
        add = add.assign(source_names="(added by hand) " + add["note"].fillna(""), chassis="", engines=0,
                         hp_min=np.nan, hp_max=np.nan)
        ph = pd.concat([ph, add[ph.columns]], ignore_index=True)
        print(f"[catalog] {len(add)} hand-added phases from catalog_additions.csv")
    # one spelling per line: "ATTO 2" (source) and "Atto 2" (added by hand) are the same car;
    # the spelling that isn't all caps wins
    canon = {}
    for _, names in ph.groupby([ph["make"], ph["model_line"].str.lower()])["model_line"]:
        pick = sorted(set(names), key=lambda s: (s.isupper(), s))[0]
        canon.update({n: pick for n in set(names)})
    for frame in (ph, e, g):
        frame["model_line"] = frame["model_line"].map(lambda n: canon.get(n, n))
    ph = (ph.sort_values("engines", ascending=False)
            .drop_duplicates(subset=["make", "model_line", "phase_start"])
            .sort_values(["make", "model_line", "phase_start"]))

    seg_lookup = segment_lookup()
    lines = (ph.groupby(["make", "model_line"])
               .agg(year_start=("phase_start", "min"),
                    year_end=("phase_end", lambda s: None if s.isna().any() else int(s.max())),
                    phases=("phase_start", "size"), engines=("engines", "sum"),
                    hp_min=("hp_min", "min"), hp_max=("hp_max", "max"))
               .reset_index())
    lines["segment"] = [segment_of(seg_lookup, m, l, "") for m, l in zip(lines["make"], lines["model_line"])]
    src_models = (g.groupby(["make", "model_line"])["source_model"]
                    .agg(lambda s: " | ".join(sorted(set(s)))).rename("source_models"))
    # left join: hand-added lines (Sprinter, A6 e-tron, BYD Seal...) have no source names
    lines = lines.merge(src_models, on=["make", "model_line"], how="left")
    lines["source_models"] = lines["source_models"].fillna("(added by hand)")

    model_map = (g.groupby(["make", "source_model"])
                   .agg(model_line=("model_line", "first"), year_start=("year_start", "min"))
                   .reset_index().sort_values(["make", "model_line", "source_model"]))

    engines_out = e[["make", "model_line", "variant", "variant_level", "variant_tier", "year_start", "label",
                     "fuel_type", "cylinders", "displacement_cc", "power_hp", "torque_nm", "transmission",
                     "drivetrain", "length_mm", "width_mm", "height_mm", "curb_weight_kg",
                     "hp_mismatch", "source_model"]]
    engines_out = engines_out.rename(columns={"year_start": "phase_start"}).sort_values(
        ["make", "model_line", "variant_tier", "variant", "phase_start", "power_hp"])

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines.to_csv(OUT_DIR / "lines.csv", index=False, encoding="utf-8")
    ph.to_csv(OUT_DIR / "phases.csv", index=False, encoding="utf-8")
    engines_out.to_csv(OUT_DIR / "engines.csv", index=False, encoding="utf-8")
    model_map.to_csv(OUT_DIR / "source_model_map.csv", index=False, encoding="utf-8")
    print(f"[catalog] {lines['make'].nunique()} makes, {len(lines)} model lines, {len(ph)} phases, "
          f"{len(engines_out)} engines ({int(e['hp_mismatch'].sum())} hp fixed from labels)")
    print(f"[catalog] lines without a segment yet: {(lines['segment'] == '').sum()}")
    return lines, ph, engines_out


if __name__ == "__main__":
    build()
