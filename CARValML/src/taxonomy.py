"""
Car taxonomy: brand tier, model line, segment and variant (performance) tier.

    brand tier     what the badge is worth      data/reference/brand_tiers.csv
    model line     which car it is              rules below (A5, S5, RS5 → "A5")
    segment        what kind of car             data/reference/model_lines.csv
    variant tier   performance badge on it      rules below

Variant tiers are badge-based, so they can be documented and checked:
    0 = no performance badge
    1 = sport badge        (Audi S, BMW M Performance, AMG 35/43/53, Porsche S/GTS,
                            VW GTI, Volvo Polestar Engineered, Ford ST)
    2 = performance badge  (Audi RS, BMW M, AMG 45/55/63, Porsche Turbo/GT3/GT4,
                            Quadrifoglio, Golf R, Type R, Hyundai N, Ford RS)
    3 = halo / track special (GT3 RS, GT2, CS/CSL, Black Series, GTA/GTAm)

Cosmetic packages and trim lines (S line, AMG Line, M Sport, R-Line, N Line,
R-Design, Alfa Veloce) are
NOT tiers. They are equipment, and the rules below exclude them on purpose.
"""
from pathlib import Path
import re

import numpy as np
import pandas as pd

REF_DIR = Path(__file__).resolve().parents[1] / "data" / "reference"

VARIANT_NAMES = {0: "base", 1: "sport", 2: "performance", 3: "halo"}

# cosmetic packages: stripped from the text before badge matching
_COSMETIC = re.compile(
    r"\b(s ?line|amg ?line|m ?sport\w*|r ?line|n ?line|r ?design|gt ?line|st ?line|"
    r"rs ?line|sport ?line|black ?line|m ?paket|m ?package|m ?technic|veloce)\b")


def _norm(*parts) -> str:
    """Lowercase, non-alphanumerics → spaces, padded with spaces for \\b-free matching."""
    txt = " ".join(str(p) for p in parts if isinstance(p, str))
    txt = re.sub(r"[^a-z0-9]+", " ", txt.lower())
    return f" {_COSMETIC.sub(' ', txt)} "


def _has(text: str, pattern: str) -> bool:
    return re.search(pattern, text) is not None


# ── per-brand rules: (make, model, version) → (model_line, variant_tier) ──────

def _audi(model, mv):
    m = model.strip()
    t = _norm(m, mv)
    if m == "RS":                      # model text lost; the version says which car
        v = _norm(mv)
        hit = re.search(r" (?:rs ?)?(q?\d)\b", v)
        if hit:
            code = hit.group(1)
            return (code.upper() if code.startswith("q") else f"A{code}"), 2
        return "unknown", 2
    if m in {"e-tron", "Q8 e-tron"}:
        return "Q8 e-tron", 0          # the e-tron SUV was renamed Q8 e-tron in 2023
    if m == "SQ8 e-tron":
        return "Q8 e-tron", 1
    if m == "e-tron GT":
        return "e-tron GT", 0
    if m == "RS e-tron GT":
        return "e-tron GT", 2
    if m == "TTS":
        return "TT", 1
    if m == "TT RS":
        return "TT", 2
    if m == "S2":
        return "S2", 1                 # 1990s coupe, its own car
    hit = re.match(r"^RS ?Q(\d)$", m)
    if hit:
        return f"Q{hit.group(1)}", 2
    hit = re.match(r"^RS ?(\d)$", m)
    if hit:
        return f"A{hit.group(1)}", 2
    hit = re.match(r"^SQ(\d)( e-tron)?$", m)
    if hit:
        return f"Q{hit.group(1)}{hit.group(2) or ''}", 1
    hit = re.match(r"^S(\d)( e-tron)?$", m)
    if hit:
        return f"A{hit.group(1)}{hit.group(2) or ''}", 1
    if m in {"A6 allroad", "A4 allroad"}:
        return m.split()[0], 0         # raised estate body; same model line
    if m == "Q7 e-tron":
        return "Q7", 0
    if m == "R8":
        return "R8", 3 if _has(t, r" gt ") else 2   # "V10 performance" is the normal R8 since 2019
    return m, 0


_BMW_SERIES_M = {"M2": "2 Series", "M3": "3 Series", "M4": "4 Series", "M5": "5 Series",
                 "M6": "6 Series", "M8": "8 Series", "1er M Coupé": "1 Series", "1er M Coup�": "1 Series"}


def _bmw(model, mv):
    m = model.strip()
    t = _norm(m, mv)
    halo = _has(t, r" csl | cs | gts | cs | 3 0 csl | m4 cs ")
    m_perf_text = _has(t, r" m ?\d{2,3} ?[id]? | m ?\d{2,3}[id] | m ?(35|40|50|60|70)[id]? ")
    if m in _BMW_SERIES_M:
        return _BMW_SERIES_M[m], 3 if halo else 2
    if m in {"M1", "Z8"}:
        return m, 2
    if m == "XM":
        return "XM", 2
    hit = re.match(r"^(X\d|Z\d) M$", m)
    if hit:                            # "X5 M" mixes real X5 M with X5 M50d/M60i
        if _has(t, r" m ?(35|40|50|60)[id]? "):
            return hit.group(1), 1
        if _has(t, r" [xs] ?drive ?\d{2}[di] "):   # mislabeled ordinary xDrive20d etc.
            return hit.group(1), 0
        return hit.group(1), 2
    hit = re.match(r"^M(\d)\d{2}$", m)  # M850, M550
    if hit:
        return f"{hit.group(1)} Series", 1
    hit = re.match(r"^(\d)\d{2}$", m)
    if hit:
        return f"{hit.group(1)} Series", 1 if m_perf_text else 0
    if m.startswith("Active Hybrid"):
        return f"{m.split()[-1]} Series", 0
    if re.match(r"^(X\d|Z\d|i\d|iX\d?)$", m):
        return m, 1 if m_perf_text else 0
    return m, 0


_MB_LINE = {"A": "A-Class", "B": "B-Class", "C": "C-Class", "E": "E-Class", "S": "S-Class",
            "G": "G-Class", "V": "V-Class", "CL": "CLA"}


def _mercedes(model, mv):
    m = model.strip()
    t = _norm(m, mv)
    if m == "AMG GT":
        if _has(t, r" black series "):
            return "AMG GT", 3
        if _has(t, r" (43|53) "):
            return "AMG GT", 1
        return "AMG GT", 2
    if m == "Maybach S-Klasse":
        return "S-Class", 0
    if m == "SL Roadster AMG":
        return "SL", 1
    tokens = m.split()
    first = tokens[0]
    if first.isdigit() or first in {"Marco"}:
        line = "V-Class" if first == "Marco" else "unknown"
    elif first in {"EQE", "EQS"} and len(tokens) > 1 and tokens[1] == "SUV":
        line = f"{first} SUV"
    else:
        line = _MB_LINE.get(first, first)
    tier = 0
    hit = re.search(r"\b(\d{2})\b", " ".join(tokens[1:]))
    amg = "AMG" in tokens or first.startswith("EQ")
    if hit and amg:
        num = int(hit.group(1))
        if num in {45, 55, 63, 65}:
            tier = 2
        elif num in {35, 43, 53}:
            tier = 1
    if _has(t, r" black series "):
        tier = 3
    return line, tier


_PORSCHE_911 = {"911", "991", "992", "997", "996", "993", "930", "Targa"}
_PORSCHE_718 = {"Boxster", "Cayman", "718", "718 Spyder"}


def _porsche(model, mv):
    m = model.strip()
    t = _norm(m, mv)
    if m in {"Carrera GT", "918"}:
        # Real ones are EUR 1M+ (above the loader's price cap). Every listing
        # below the cap was a mislabeled 911 Carrera GTS/4S or Cayman GT4 RS.
        m = "718" if _has(_norm(mv), r" cayman | boxster | 718 ") else "911"
    if m in _PORSCHE_911:
        line = "911"
    elif m in _PORSCHE_718:
        line = "718 Boxster/Cayman"
    else:
        line = m
    if line in {"Carrera GT", "918"}:
        return line, 3
    if _has(t, r" gt3 ?rs | gt2 | sport classic | s t | gt4 ?rs | spyder rs | dakar | turbo gt "):
        return line, 3
    if m == "718 Spyder" or _has(t, r" turbo | gt3 | gt4 | spyder "):
        return line, 2
    if _has(t, r" 4s | s | gts | 4 gts | carrera s | targa 4s "):
        return line, 1
    return line, 0


def _alfa(model, mv):
    m = model.strip()
    t = _norm(m, mv)
    if m == "Quadrifoglio":
        v = _norm(mv)
        line = next((x.title() for x in ["giulia", "stelvio", "giulietta"] if f" {x} " in v), "unknown")
        return line, 2
    line = m
    if _has(t, r" gtam | gta ") and m == "Giulia":
        return line, 3
    if _has(t, r" gta "):
        return line, 2                 # 147/156 GTA
    if _has(t, r" quadrifoglio | qv | q v "):
        return line, 2 if m in {"Giulia", "Stelvio"} else 1   # QV on small cars = warm
    return line, 0                     # Veloce is a trim line (treated as cosmetic)


def _volvo(model, mv):
    m = model.strip().replace(" Cross Country", "")   # raised body, same line
    t = _norm(model, mv)
    if _has(t, r" polestar engineered "):
        return m, 1
    if _has(t, r" polestar "):
        return m, 2
    return m, 0


_VW_LINE = {"Golf Variant": "Golf", "Golf Plus": "Golf", "Golf GTI": "Golf", "Golf GTE": "Golf",
            "Golf R": "Golf", "Golf Cabriolet": "Golf", "Golf Sportsvan": "Golf", "e-Golf": "Golf",
            "Passat Variant": "Passat", "Tiguan Allspace": "Tiguan", "New Beetle": "Beetle",
            "Maggiolino": "Beetle", "T5 Caravelle": "Transporter", "T5 Multivan": "Transporter",
            "T5 Transporter": "Transporter", "T6 Transporter": "Transporter",
            "T6 Multivan": "Transporter", "T6 Kombi": "Transporter"}


def _vw(model, mv):
    m = model.strip()
    t = _norm(m, mv)
    line = _VW_LINE.get(m, m)
    if m == "Golf R" or _has(t, r" r32 | r ") :
        return line, 2
    if m in {"Golf GTI"} or _has(t, r" gti | gtd | gte | gli "):
        return line, 1
    return line, 0


def _ford(model, mv):
    m = model.strip()
    t = _norm(m, mv)
    line = {"Focus C-Max": "C-Max", "Grand C-Max": "C-Max", "F 150": "F-150"}.get(m, m)
    if _has(t, r" shelby | gt500 | gt350 "):
        return line, 3
    if _has(t, r" rs | raptor "):
        return line, 2
    if _has(t, r" st "):
        return line, 1
    return line, 0


def _hyundai(model, mv):
    m = model.strip()
    t = _norm(m, mv)
    line = {"SANTA FE": "Santa Fe", "Grand Santa Fe": "Santa Fe", "TUCSON": "Tucson",
            "VELOSTER": "Veloster", "BAYON": "Bayon"}.get(m, m)
    return line, 2 if _has(t, r" n ") else 0


def _generic(badges):
    """Brands whose performance badge is a single word in the version text."""
    def rule(model, mv):
        t = _norm(model, mv)
        for tier, pat in badges:
            if _has(t, pat):
                return model.strip(), tier
        return model.strip(), 0
    return rule


_RULES = {
    "Audi": _audi, "BMW": _bmw, "Mercedes-Benz": _mercedes, "Porsche": _porsche,
    "Alfa Romeo": _alfa, "Volvo": _volvo, "Volkswagen": _vw, "Ford": _ford, "Hyundai": _hyundai,
    "Honda": _generic([(2, r" type r ")]),
    "Suzuki": lambda model, mv: (("S-Cross" if model.strip() == "SX4 S-Cross" else model.strip()),
                                 1 if _has(_norm(model, mv), r" swift sport | sport ") and model.strip() == "Swift" else 0),
    "Maserati": _generic([(2, r" trofeo "), (1, r" gts | s ")]),
    "Aston Martin": lambda model, mv: ({"V8": "Vantage"}.get(model.strip(), model.strip()), 0),  # V8 Vantage
    "Tesla": _generic([(2, r" plaid "), (1, r" performance ")]),
    "Kia": _generic([(1, r" gt ")]),
    "Mitsubishi": _generic([(2, r" evo | evolution ")]),
    "Renault": _generic([(2, r" rs | r s | trophy ")]),
    "Opel": _generic([(2, r" opc "), (1, r" gsi ")]),
    "Skoda": _generic([(1, r" rs | vrs ")]),
    "Seat": _generic([(1, r" cupra ")]),
    "Mini": _generic([(1, r" jcw | john cooper works ")]),
    "Peugeot": _generic([(1, r" gti ")]),
}


def line_and_variant(make: str, model: str, model_version=None) -> tuple[str, int]:
    rule = _RULES.get(make)
    model = str(model)
    mv = model_version if isinstance(model_version, str) else ""
    if rule is None:
        return model.strip(), 0
    return rule(model, mv)


# ── reference tables ──────────────────────────────────────────────────────────

def load_brand_tiers() -> pd.DataFrame:
    return pd.read_csv(REF_DIR / "brand_tiers.csv")


def load_model_lines() -> pd.DataFrame:
    path = REF_DIR / "model_lines.csv"
    return pd.read_csv(path) if path.exists() else pd.DataFrame(columns=["brand", "model_line", "segment"])


def segment_lookup() -> dict:
    """(brand, line) → segment, ignoring capitalisation ("SCENIC" = "Scenic").
    Hand-set rows win over drafted ones when both spellings are listed."""
    seg = load_model_lines()
    if "segment_source" in seg.columns:
        seg = seg.assign(_manual=seg["segment_source"].eq("manual")).sort_values("_manual", kind="stable")
    return {(str(b).lower(), str(l).lower()): s for b, l, s in zip(seg["brand"], seg["model_line"], seg["segment"])}


def segment_of(lookup: dict, brand, line, default="unknown") -> str:
    return lookup.get((str(brand).lower(), str(line).lower()), default)


def apply_taxonomy(df: pd.DataFrame) -> pd.DataFrame:
    """Adds brand_tier, model_line, segment, variant_tier (needs manufacturer, model, model_version)."""
    out = df.copy()
    mv = out["model_version"] if "model_version" in out.columns else pd.Series(None, index=out.index)
    lv = [line_and_variant(a, b, c) for a, b, c in zip(out["manufacturer"], out["model"], mv)]
    out["model_line"] = [x[0] for x in lv]
    out["variant_tier"] = [x[1] for x in lv]
    tiers = load_brand_tiers().set_index("brand")["tier"]
    out["brand_tier"] = out["manufacturer"].map(tiers).astype(float)
    seg = segment_lookup()
    out["segment"] = [segment_of(seg, b, l) for b, l in zip(out["manufacturer"], out["model_line"])]
    return out


def write_review(df: pd.DataFrame, path) -> pd.DataFrame:
    """Every model line x variant tier with counts, median hp/price and examples,
    for manual review of the rules and reference tables (opens in Excel)."""
    rev = (df.groupby(["manufacturer", "model_line", "segment", "brand_tier", "variant_tier"])
             .agg(listings=("price", "size"), median_hp=("engine_hp", "median"),
                  median_price=("price", "median"), median_year=("year", "median"),
                  raw_models=("model", lambda s: ", ".join(s.value_counts().index[:6].astype(str))),
                  example_versions=("model_version", lambda s: " ; ".join(
                      s.dropna().astype(str).value_counts().index[:4])))
             .reset_index())
    rev.insert(5, "variant", rev["variant_tier"].map(VARIANT_NAMES))
    rev = rev.sort_values(["manufacturer", "model_line", "variant_tier"])
    rev.to_csv(path, index=False, encoding="utf-8-sig")
    return rev
