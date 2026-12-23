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

Rule versions (`rules=`), so an older model's training frame still reproduces:
    1   the rules eu_v4 … eu_v7 were trained with
    2   eu_v8 (audit 2026-11-11): Volkswagen no longer reads a lone "R" as a Golf R
        (706 of 905 VW tier-2 rows were "R-Kamera", "H&R", "RDC R"), Opel's "OPC Line"
        trim is cosmetic, and BMW / Audi / Mercedes also read the badge from the
        version text (M140i, "S5 Sportback" under model A5, "E 53 AMG" under E-Class).
        `demote_implausible_tiers` then drops a badge whose power doesn't fit.
"""
from pathlib import Path
import re

import numpy as np
import pandas as pd

REF_DIR = Path(__file__).resolve().parents[1] / "data" / "reference"

VARIANT_NAMES = {0: "base", 1: "sport", 2: "performance", 3: "halo"}
CURRENT_RULES = 2

# cosmetic packages: stripped from the text before badge matching
_COSMETIC = re.compile(
    r"\b(s ?line|amg ?line|m ?sport\w*|r ?line|n ?line|r ?design|gt ?line|st ?line|"
    r"rs ?line|sport ?line|black ?line|m ?paket|m ?package|m ?technic|veloce)\b")
# rules 2: "OPC Line" is a body kit on a 90 hp Corsa, not an OPC (171 of 377 Opel tier-2
# rows), and a reversing camera ("R-Kamera", "Rückfahrkamera", "R.CAM") is equipment whose
# "R" is not a Golf R
_COSMETIC_V2 = re.compile(
    r"\b(s ?line|amg ?line|m ?sport\w*|r ?line|n ?line|r ?design|gt ?line|st ?line|"
    r"rs ?line|sport ?line|black ?line|m ?paket|m ?package|m ?technic|veloce|opc ?line|"
    r"r ?kam\w*|r ?cam\w*|r ?[uü]?ckfahr\w*|rfk)\b")   # "Rückfahrkamera" arrives as "r ckfahrkamera" (ü → space)


def _norm(*parts, rules: int = 1) -> str:
    """Lowercase, non-alphanumerics → spaces, padded with spaces for \\b-free matching."""
    txt = " ".join(str(p) for p in parts if isinstance(p, str))
    txt = re.sub(r"[^a-z0-9]+", " ", txt.lower())
    cosmetic = _COSMETIC_V2 if rules >= 2 else _COSMETIC
    return f" {cosmetic.sub(' ', txt)} "


def _has(text: str, pattern: str) -> bool:
    return re.search(pattern, text) is not None


# ── per-brand rules: (make, model, version) → (model_line, variant_tier) ──────

def _audi_from_version(m: str, t: str) -> int:
    """Rules 2: the badge named in the version text when the model field only says the
    line ("A5" + "S5 Sportback 3.0 TFSI" was tier 0; 98 rows in the audit). The digit
    must match the model's own, so "A4 ... S4 Optik" (a look-alike kit) is the only
    way to get it wrong, and the power check behind it catches those."""
    hit = re.match(r"^(A|Q)(\d)$", m)
    if hit:
        d = hit.group(2)
        if hit.group(1) == "A":
            if _has(t, rf" rs ?{d} "):
                return 2
            if _has(t, rf" s{d} "):
                return 1
        else:
            if _has(t, rf" rs ?q ?{d} "):
                return 2
            if _has(t, rf" sq ?{d} "):
                return 1
    if m == "TT":
        if _has(t, r" tt ?rs | rs "):
            return 2
        if _has(t, r" tts "):
            return 1
    return 0


def _audi(model, mv, rules=1):
    m = model.strip()
    t = _norm(m, mv, rules=rules)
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
    if rules >= 3 and m == "S e-tron GT":
        return "e-tron GT", 1
    if m == "RS e-tron GT":
        return "e-tron GT", 2
    if m == "TTS":
        return "TT", 1
    if m == "TT RS":
        return "TT", 2
    if m == "S2":
        return "S2", 1                 # 1990s coupe, its own car
    if rules >= 3 and m == "A1" and _has(t, r" 1 of 333 | a1 quattro "):
        return "A1", 3                 # the 2012 A1 quattro (256 hp, 333 built), not an A1 with four-wheel drive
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
    return m, _audi_from_version(m, t) if rules >= 2 else 0


_BMW_SERIES_M = {"M2": "2 Series", "M3": "3 Series", "M4": "4 Series", "M5": "5 Series",
                 "M6": "6 Series", "M8": "8 Series", "1er M Coupé": "1 Series", "1er M Coup�": "1 Series"}

# M Performance badges: M135i, M240i xDrive, M340d, M550d, M760Li, M50d, X3 M40d, "M 340i".
# Rules 1 needed a space right after the i/d, so "M140iA" and "M550dA" (German automatic
# suffix) missed; rules 2 allows the gearbox / drive suffix.
_BMW_M_PERF_V1 = r" m ?\d{2,3} ?[id]? | m ?\d{2,3}[id] | m ?(35|40|50|60|70)[id]? "
_BMW_M_PERF_V2 = (r" (?:m\d?(?:35|40|50|60|70)(?:[ide]|li|le)?"      # M140i, M50d, M760Li, M760 e
                  r"|m \d(?:35|40|50|60|70)(?:[ide]|li|le)?"         # "M 340i", "M 235 xDrive"
                  r"|m (?:35|40|50|60|70)(?:[ide]|li|le))"            # "X5 M 50d" (not "M 50 Jahre")
                  r"(?:a|x|xdrive)? ")


def _bmw(model, mv, rules=1):
    m = model.strip()
    t = _norm(m, mv, rules=rules)
    halo = _has(t, r" csl | cs | gts | cs | 3 0 csl | m4 cs ")
    m_perf_text = _has(t, _BMW_M_PERF_V2 if rules >= 2 else _BMW_M_PERF_V1)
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
        # mislabeled ordinary xDrive20d etc.; rules 2 also "20d M Sport", "30e" (19 "X4 M"
        # rows in the audit frame with 184-218 hp were these)
        if _has(t, r" (?:[xs] ?drive ?)?\d{2}[die] " if rules >= 2 else r" [xs] ?drive ?\d{2}[di] "):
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


_AMG_V2 = r" (?:amg ?(35|43|45|53|55|63|65)|(35|43|45|53|55|63|65) ?amg) "


def _mercedes(model, mv, rules=1):
    m = model.strip()
    t = _norm(m, mv, rules=rules)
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
    elif rules >= 3 and first == "CL" and (len(tokens) == 1 or re.match(r"[4-6]\d\d$|[56][35]$", tokens[1])):
        line = "CL"                    # the big S-Class coupe (CL 500, CL 63 AMG), a CLA until rules 3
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
    elif rules >= 2:
        # the badge sits in the version text ("E 220" + "E 53 AMG 4Matic+", 71 rows in the
        # audit); "AMG Line" is already stripped as cosmetic, so "AMG" here means the car
        hit = re.search(_AMG_V2, t)
        if hit:
            num = int(hit.group(1) or hit.group(2))
            tier = 2 if num in {45, 55, 63, 65} else 1
    if _has(t, r" black series "):
        tier = 3
    return line, tier


_PORSCHE_911 = {"911", "991", "992", "997", "996", "993", "930", "Targa"}
_PORSCHE_718 = {"Boxster", "Cayman", "718", "718 Spyder"}


def _porsche(model, mv, rules=1):
    m = model.strip()
    t = _norm(m, mv, rules=rules)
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


def _alfa(model, mv, rules=1):
    m = model.strip()
    t = _norm(m, mv, rules=rules)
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


def _volvo(model, mv, rules=1):
    m = model.strip().replace(" Cross Country", "")   # raised body, same line
    t = _norm(model, mv, rules=rules)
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


# Rules 2: an R is only an R next to the model name, the body, the engine or the gearbox
# ("Golf R", "Golf VII R", "Cabriolet R", "2.0 TSI R 4Motion", "DSG R", "R32"). A lone " r "
# token matched "R-Kamera", "H&R", "RDC R" and "teilb. Rücksb." in 706 of 905 VW tier-2
# rows (median 177 hp); with the camera words stripped first, the gearbox / engine forms
# are safe to allow.
_VW_R_V2 = (r" (?:golf|tiguan|t roc|touareg|arteon|scirocco|variant|lim|cabrio|cabriolet|brake|hybrid|"
            r"2 0|dsg|4motion|4mo|4m|4x4|tsi|tfsi)(?: (?:[4-8]|iv|v|vi|vii|viii)){0,2}(?: lim)? r "
            r"| r32 | r36 |tsi r | r (?:4motion|4mo|4m|4x4|bmt|dsg|performance|2 0|vi|vii|viii|mk\d) ")
# (no "polo": "Polo 6.R" is the chassis code 6R, and the Polo R WRC is a handful of cars)


def _vw(model, mv, rules=1):
    m = model.strip()
    t = _norm(m, mv, rules=rules)
    line = _VW_LINE.get(m, m)
    if m == "Golf R" or _has(t, _VW_R_V2 if rules >= 2 else r" r32 | r "):
        return line, 2
    if m in {"Golf GTI"} or _has(t, r" gti | gtd | gte | gli "):
        return line, 1
    return line, 0


def _ford(model, mv, rules=1):
    m = model.strip()
    t = _norm(m, mv, rules=rules)
    line = {"Focus C-Max": "C-Max", "Grand C-Max": "C-Max", "F 150": "F-150"}.get(m, m)
    if _has(t, r" shelby | gt500 | gt350 "):
        return line, 3
    if _has(t, r" rs | raptor "):
        return line, 2
    if _has(t, r" st "):
        return line, 1
    return line, 0


def _hyundai(model, mv, rules=1):
    m = model.strip()
    t = _norm(m, mv, rules=rules)
    line = {"SANTA FE": "Santa Fe", "Grand Santa Fe": "Santa Fe", "TUCSON": "Tucson",
            "VELOSTER": "Veloster", "BAYON": "Bayon"}.get(m, m)
    return line, 2 if _has(t, r" n ") else 0


def _generic(badges):
    """Brands whose performance badge is a single word in the version text."""
    def rule(model, mv, rules=1):
        t = _norm(model, mv, rules=rules)
        for tier, pat in badges:
            if _has(t, pat):
                return model.strip(), tier
        return model.strip(), 0
    return rule


_RULES = {
    "Audi": _audi, "BMW": _bmw, "Mercedes-Benz": _mercedes, "Porsche": _porsche,
    "Alfa Romeo": _alfa, "Volvo": _volvo, "Volkswagen": _vw, "Ford": _ford, "Hyundai": _hyundai,
    "Honda": _generic([(2, r" type r ")]),
    "Suzuki": lambda model, mv, rules=1: (("S-Cross" if model.strip() == "SX4 S-Cross" else model.strip()),
                                          1 if _has(_norm(model, mv), r" swift sport | sport ") and model.strip() == "Swift" else 0),
    "Maserati": _generic([(2, r" trofeo "), (1, r" gts | s ")]),
    "Aston Martin": lambda model, mv, rules=1: ({"V8": "Vantage"}.get(model.strip(), model.strip()), 0),  # V8 Vantage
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


def line_and_variant(make: str, model: str, model_version=None, rules: int = 1) -> tuple[str, int]:
    """`rules` picks the rule version (see the module docstring). The default stays 1 so
    every caller that doesn't say (the API serving eu_v7, the catalog builder) keeps the
    behaviour its data was built with; training passes `config.taxonomy_rules`."""
    rule = _RULES.get(make)
    model = str(model)
    mv = model_version if isinstance(model_version, str) else ""
    if rule is None:
        return model.strip(), 0
    return rule(model, mv, rules)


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


def apply_taxonomy(df: pd.DataFrame, rules: int = 1) -> pd.DataFrame:
    """Adds brand_tier, model_line, segment, variant_tier (needs manufacturer, model, model_version)."""
    out = df.copy()
    mv = out["model_version"] if "model_version" in out.columns else pd.Series(None, index=out.index)
    lv = [line_and_variant(a, b, c, rules) for a, b, c in zip(out["manufacturer"], out["model"], mv)]
    out["model_line"] = [x[0] for x in lv]
    out["variant_tier"] = [x[1] for x in lv]
    tiers = load_brand_tiers().set_index("brand")["tier"]
    out["brand_tier"] = out["manufacturer"].map(tiers).astype(float)
    seg = segment_lookup()
    out["segment"] = [segment_of(seg, b, l) for b, l in zip(out["manufacturer"], out["model_line"])]
    return out


# A badge whose power is under half of what the same badge makes on the same line is not
# believed. The eu_v7 frame with rules 2 showed a valley there: real old performance cars
# sit at 0.55-0.6 against medians set by modern ones (a 930 Turbo's 300 hp against the
# 911 tier-2 median of 510, a W220 S 55 AMG's 360 against 612), while under 0.5 it is a
# wrong power value (Taycan 4S listed with 190 hp) or a look-alike kit ("19\" RS4" wheels
# on a 190 hp A4). 265 of 39,000 tier claims fell under 0.5.
TIER_HP_RATIO = 0.5
TIER_MIN_ROWS = 10


def demote_implausible_tiers(df: pd.DataFrame, ratio: float = TIER_HP_RATIO,
                             min_rows: int = TIER_MIN_ROWS, rules: int = CURRENT_RULES) -> pd.DataFrame:
    """Power sanity check behind the badge rules, for tier ≥ 1 rows whose hp is under
    `ratio` × the median hp of the same make / line / tier (at least `min_rows` rows
    claiming it; rows without hp are left alone). Which side is wrong depends on where
    the badge came from:
      - badge in the structured model field ("M3", "RS 5", "Golf R", "A 45 AMG"): the
        badge is trusted and the power is blanked (an "M3" with 180 hp is a typo)
      - badge only in the free version text ("Taycan 4S" at 190 hp, "A4 ... RS4 Umbau"):
        the row goes back to tier 0
    Electric cars are exempt: registration papers list the continuous rating, not the
    peak (a Taycan 4S is listed with 190 hp against its 530), so 111 of the 265 rows the
    check first caught were Taycans whose badge was right.
    Adds `tier_demoted` and `hp_blanked` (0/1) and keeps the power as listed in `engine_hp_raw`."""
    out = df.copy()
    out["engine_hp_raw"] = out["engine_hp"]
    electric = out["fuel_type"].eq("Electric") if "fuel_type" in out.columns else pd.Series(False, index=out.index)
    claims = (out["variant_tier"] > 0) & ~electric
    g = out[claims].groupby(["manufacturer", "model_line", "variant_tier"])["engine_hp"]
    med = g.transform("median")
    n = g.transform("size")
    low = pd.Series(False, index=out.index)
    low.loc[claims] = ((n >= min_rows) & (out.loc[claims, "engine_hp"] < ratio * med)).to_numpy()
    model_tier = pd.Series([line_and_variant(a, b, None, rules)[1] for a, b in
                            zip(out.loc[low, "manufacturer"], out.loc[low, "model"])], index=out.index[low])
    from_model = low.copy()
    from_model.loc[low] = (model_tier >= out.loc[low, "variant_tier"]).to_numpy()
    out["hp_blanked"] = from_model.astype(int)
    out["tier_demoted"] = (low & ~from_model).astype(int)
    out.loc[from_model, "engine_hp"] = np.nan
    out.loc[low & ~from_model, "variant_tier"] = 0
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
