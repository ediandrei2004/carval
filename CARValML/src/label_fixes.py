"""
Repairs found by the audit of 2026-12-28 (eu_v10 only, config flag `audit_fixes`).

    fix_labels(df, rules)     cars under the wrong line or version tier, where the POWER settles it:
                              a title without the "M" of an M340i, "Tiptronic S" read as a Carrera S,
                              "3.0 Turbo PDK" read as a 911 Turbo, an SL 350 filed as an SLR McLaren
    generation_codes(df)      the chassis code the seller wrote ("F30", "991"), when there is exactly one:
                              it settles the generation of cars registered in a changeover year
    fix_drivetrain(df)        Germany 2023: "xDrive20d", "4-Matic", "4 Motion" are 4WD too; the "Q4" in
                              Audi's Q4 e-tron isn't
    fix_engine_sizes(df)      Germany 2023 has no engine size, only the catalog's guess. Where 5+ titles of
                              the same car (make, line, power, fuel, year) write one and 80% agree, that
                              size wins ("Octavia 2.0 TSI RS", filled as 1.4)
    add_shape(df)             saloon / estate / coupe / ... from the title, then AutoScout24's body field
"""
import re

import numpy as np
import pandas as pd

DIESEL = {"Diesel", "Electric/Diesel"}


def _text(df: pd.DataFrame) -> pd.Series:
    return df["model"].astype(str) + " " + df["model_version"].fillna("").astype(str)


def _tiers(df: pd.DataFrame) -> pd.Series:
    """The corrected variant_tier (NaN = leave as it is)."""
    M, L, T = df["manufacturer"], df["model_line"], df["variant_tier"]
    H, Y, m = df["engine_hp"], df["year"], df["model"].astype(str)
    die = df["fuel_type"].isin(DIESEL)
    electric = df["fuel_type"].eq("Electric")
    pet = ~die & ~electric
    new = pd.Series(np.nan, index=df.index)

    def put(mask, tier):
        new[mask.fillna(False) & new.isna()] = tier

    # BMW: M Performance cars whose title lacks the M, told by a power only they have
    b = M.eq("BMW")
    perf = (m.isin(["140", "240", "235"]) & (H >= 300)
            | m.eq("135") & (((Y >= 2012) & H.isin([300, 320, 326, 317])) | (Y >= 2019))
            | m.isin(["340", "440"]) & ((H >= 368) | (die & (H >= 335)))
            | m.eq("550") & ((die & H.between(379, 401)) | (pet & H.isin([462, 530])))
            | m.eq("850") & (Y >= 2018)
            | L.eq("X3") & H.isin([360, 326, 340, 354, 398]) | L.eq("X4") & H.isin([360, 326, 340, 354])
            | L.isin(["X5", "X6"]) & ((die & H.between(379, 401)) | H.eq(530)) | L.eq("X7") & H.eq(530)
            | L.eq("Z4") & (Y >= 2019) & H.eq(340) | L.eq("X2") & H.eq(306))
    put(b & T.eq(0) & perf & ~electric, 1)
    # and full M cars at tier 0, or M badges on cars with M Performance power
    put(b & T.eq(0) & ~electric & ((L.isin(["X3", "X4"]) & (H >= 475)) | (L.isin(["X5", "X6"]) & (H >= 550))), 2)
    lite = (L.isin(["X3", "X4"]) & (H < 420) & ~(L.eq("X3") & H.eq(343))
            | L.isin(["X5", "X6"]) & (Y >= 2012) & ((H < 500) | H.eq(530))
            | m.eq("X2 M") | m.eq("M2") & (H < 365) | m.eq("M4") & (H < 425) | m.eq("M5") & (H < 495) & (Y >= 2005)
            | m.eq("Z4 M") & ((Y >= 2009) | (H < 300)))
    # tier 1 only with M Performance power; an ordinary xDrive30d behind an "X5 M" name is tier 0
    put(b & T.eq(2) & ~electric & lite & (H >= 300), 1)
    put(b & T.eq(2) & ~electric & lite & (H < 300), 0)

    put(M.eq("Mini") & T.eq(1) & ~electric & (H < 200), 0)                       # "JCW" body kits
    put(M.eq("Opel") & T.eq(2) & ((L.eq("Insignia") & (H < 320)) | (L.eq("Astra") & (H < 199))
                                  | (L.eq("Corsa") & (H < 190))
                                  | L.isin(["Adam", "Mokka", "Combo", "Cascada", "Tigra", "Grandland"])), 0)
    put(L.eq("Mustang") & T.eq(3) & (Y >= 2005) & (H < 500), 0)                  # Shelby look
    put(M.eq("Seat") & L.eq("Leon") & T.eq(0) & (H >= 240) & df["fuel_type"].eq("Gasoline"), 1)   # Cupra
    put(L.eq("SLS") & T.eq(0), 2)
    put(L.eq("EQS") & T.eq(0) & (H >= 650), 1)                                   # EQS 53
    return new


def _porsche_tiers(df: pd.DataFrame) -> pd.Series:
    """Badge rules again on the title without "Tiptronic S" (a gearbox) and, on cars from 2010 on, without
    the "3.0 Turbo" that describes an ordinary turbocharged engine."""
    from .taxonomy import line_and_variant
    p = df[df["manufacturer"].eq("Porsche") & df["variant_tier"].isin([1, 2])]
    v = p["model_version"].fillna("").astype(str)
    clean = v.str.replace(r"\btip\w*[\s-]*s\b", " ", case=False, regex=True)
    low = p["engine_hp"] < np.where(p["model_line"].eq("911"), 480, 400)
    eng = clean.str.replace(r"\b(?:2|2[.,]5|2[.,]0|3[.,]0)\s*(?:l\s*)?(?:v6\s*)?(?:bi-?|twin-?)?turbo\b", " ", case=False, regex=True)
    clean = eng.where((p["year"] >= 2010) & low, clean)
    hit = clean != v
    new = pd.Series(np.nan, index=df.index)
    new.loc[p.index[hit]] = [line_and_variant("Porsche", a, b, 3)[1] for a, b in zip(p.loc[hit, "model"], clean[hit])]
    return new


def fix_labels(df: pd.DataFrame, rules: int) -> pd.DataFrame:
    from .model_fixes import relabel
    H, L, M = df["engine_hp"], df["model_line"], df["manufacturer"]
    rename = pd.Series(None, index=df.index, dtype=object)
    ev6 = M.eq("Audi") & L.eq("A6") & df["fuel_type"].eq("Electric") & (df["year"] >= 2024)
    rename[ev6] = np.where(df.loc[ev6, "variant_tier"] > 0, "S6 e-tron", "A6 e-tron")
    rename[M.eq("Mercedes-Benz") & L.eq("SLR") & (H < 600)] = "SL"               # the real one has 626 hp
    rename[M.eq("BMW") & L.eq("M1") & (df["year"] >= 2005)] = "135"              # M135i / M140i; the M1 is from 1978
    rename[M.eq("Ford") & L.eq("Ranger Raptor")] = "Ranger"
    raptor = rename.eq("Ranger")
    out = relabel(df, rename.dropna(), rules)
    out.loc[raptor, "variant_tier"] = 2
    before = out["variant_tier"].copy()
    new = _tiers(out)
    new = new.fillna(_porsche_tiers(out))
    out["variant_tier"] = new.fillna(out["variant_tier"]).astype(before.dtype)
    out.attrs["label_fixes"] = {"line": int(rename.notna().sum()), "tier": int((before != out["variant_tier"]).sum())}
    return out


# chassis codes per generation of generations.csv; only lines whose sellers write them
CODES = {
    "BMW": {"1 Series": {"E87": "E87 E81 E82 E88", "F20": "F20 F21", "F40": "F40", "F70": "F70"},
            "3 Series": {"E36": "E36", "E46": "E46", "E90": "E90 E91 E92 E93", "F30": "F30 F31 F34 F80",
                         "G20": "G20 G21 G80 G81"},
            "4 Series": {"F32": "F32 F33 F36 F82 F83", "G22": "G22 G23 G26 G82 G83"},
            "5 Series": {"E39": "E39", "E60": "E60 E61", "F10": "F10 F11 F07", "G30": "G30 G31 F90",
                         "G60": "G60 G61 G90 G99"},
            "X1": {"E84": "E84", "F48": "F48", "U11": "U11"}, "X3": {"E83": "E83", "F25": "F25", "G01": "G01 F97", "G45": "G45"},
            "X4": {"F26": "F26", "G02": "G02 F98"}, "X5": {"E53": "E53", "E70": "E70", "F15": "F15 F85", "G05": "G05 F95"}},
    "Audi": {"A3": {"8L": "8L", "8P": "8P 8PA", "8V": "8V", "8Y": "8Y"}, "A4": {"B6": "B6", "B7": "B7", "B8": "B8", "B9": "B9"},
             "A5": {"8T": "8T", "F5": "F5", "B10": "B10"}, "A6": {"C6": "C6 4F", "C7": "C7 4G", "C8": "C8 4K", "C9": "C9"}},
    "Mercedes-Benz": {"A-Class": {"W168": "W168", "W169": "W169", "W176": "W176", "W177": "W177"},
                      "C-Class": {"W203": "W203 S203", "W204": "W204 S204 C204", "W205": "W205 S205 C205 A205", "W206": "W206 S206"},
                      "E-Class": {"W211": "W211 S211", "W212": "W212 S212", "W213": "W213 S213", "W214": "W214 S214"},
                      "CLA": {"C117": "C117 X117", "C118": "C118 X118", "C174": "C174 X174"}},
    "Porsche": {"911": {"964": "964", "993": "993", "996": "996", "997": "997", "991": "991", "992": "992"},
                "718 Boxster/Cayman": {"986": "986", "987": "987", "981": "981", "982": "982"},
                "Cayenne": {"955": "955 957", "958": "958", "9YA": "9YA 9Y0 9Y3"}, "Panamera": {"970": "970", "971": "971", "976": "976"}},
}


def generation_codes(df: pd.DataFrame) -> pd.Series:
    """The generation the ad itself names, or None (no code, or codes of two generations)."""
    out = pd.Series(None, index=df.index, dtype=object)
    text = _text(df)
    if "description" in df.columns:
        text = text + " " + df["description"].fillna("").astype(str).str[:1500]
    text = text.str.upper()
    for make, lines in CODES.items():
        for line, gens in lines.items():
            t = text[df["manufacturer"].eq(make) & df["model_line"].eq(line)]
            if t.empty:
                continue
            hits = pd.DataFrame({g: t.str.contains(r"(?<![A-Z0-9])(?:" + "|".join(c.split()) + r")(?:\.[12])?(?![A-Z0-9])")
                                 for g, c in gens.items()})
            one = hits[hits.sum(axis=1) == 1]
            if len(one):
                out.loc[one.index] = one.idxmax(axis=1)
    return out


def fix_generations(df: pd.DataFrame) -> pd.DataFrame:
    from .generations import assign_generations
    out = df.copy()
    out["gen_choice"] = generation_codes(out)
    has = out["gen_choice"].notna()
    new = assign_generations(out[has])
    cols = ["gen_code", "gen_index", "gen_start", "design_age", "facelift"]
    moved = int((new["gen_code"] != out.loc[has, "gen_code"]).sum())
    for c in cols:
        out.loc[has, c] = new[c]
    out = out.drop(columns="gen_choice")
    out.attrs["generation_from_code"] = moved
    return out


_AWD = re.compile(r"\b(?:quattro|xdrive(?:\s?\d{2,3}[a-z]{0,2})?|4\s?-?matic\+?|4\s?-?motion|allrad|4x4|awd|4wd|all4)(?![a-z0-9])", re.I)


def fix_drivetrain(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    de = out["source"].eq("de2023")
    awd = out.loc[de, "model_version"].astype(str).str.contains(_AWD)
    q4 = out.loc[de, "model_version"].astype(str).str.contains(r"\bq4\b", case=False) & ~out.loc[de, "model_line"].astype(str).str.startswith("Q4")
    out.loc[de, "drivetrain"] = np.where(awd | q4, "4WD", "unknown")
    return out


_SIZE = r"(?<![\d.,])([0-7][.,]\d)(?![\d.,]| ?(?:t\b|%|\"|€|kWh))"


def fix_engine_sizes(df: pd.DataFrame, min_ads: int = 5, agree: float = 0.8) -> pd.DataFrame:
    out = df.copy()
    de = out["source"].eq("de2023") & ~out["fuel_type"].eq("Electric") & out["engine_hp"].notna()
    d = out.loc[de, ["manufacturer", "model_line", "fuel_type", "year"]].copy()
    d["hp"] = out.loc[de, "engine_hp"].round()
    said = pd.to_numeric(out.loc[de, "model_version"].astype(str).str.extract(_SIZE)[0].str.replace(",", "."), errors="coerce")
    said = said.where(said.between(0.8, 6.9))
    said = said.mask(d["manufacturer"].eq("Volkswagen") & said.isin([5.1, 6.1]))      # T5.1 / T6.1, not an engine
    key = ["manufacturer", "model_line", "hp", "fuel_type", "year"]
    n = d[said.notna()].assign(size=said).groupby(key + ["size"]).size().rename("n").reset_index()
    n["share"] = n["n"] / n.groupby(key)["n"].transform("sum")
    total = n.groupby(key)["n"].transform("sum")
    top = n[(total >= min_ads) & (n["share"] >= agree)]
    size = pd.Series(d.merge(top[key + ["size"]], on=key, how="left")["size"].to_numpy(), index=d.index)
    old = out.loc[de, "engine_liters"]
    use = size.notna() & (old.isna() | ((old - size).abs() > 0.11))
    out.attrs["engine_sizes"] = {"corrected": int((use & old.notna()).sum()), "filled": int((use & old.isna()).sum())}
    out.loc[use[use].index, "engine_liters"] = size[use]
    return out


# the words sellers use, first match wins ("Sportback" before "Coupé": Audi writes "A5 Sportback, Coupé-Linie")
_SHAPES = [("sportback", r"sportback|\bspb\b|gran[ -]?coup|gran[ -]?turismo|fastback|shooting brake|sport turismo"),
           ("cabrio", r"cabrio|convertible|roadster|spider|spyder|\btarga\b"),
           ("estate", r"\bavant\b|touring|\bvariant\b|t[- ]?modell|\bkombi\b|\bcombi\b|estate|station ?wagon|sportswagon|sports ?tourer|"
                      r"\bsw\b|sportbreak|allroad|alltrack|cross country|turnier|grandtour|\bst\b(?= )|\bbreak\b"),
           ("coupe", r"coup[eé]|\bcoupè"),
           ("saloon", r"limousine|\blimo\b|\blim\.?\b|berlina|berline|sedan|saloon")]
_FIELD = {"Convertible": "cabrio", "Station wagon": "estate", "Coupe": "coupe", "Sedan": "saloon", "Compact": "hatch",
          "Off-Road/Pick-up": "suv", "Van": "van"}
# sellers file these as saloons or estates; the line has neither, so the label says nothing
_NO_ESTATE = {("Audi", "A5"), ("Audi", "A7"), ("BMW", "4 Series"), ("BMW", "2 Series"), ("Audi", "A1"), ("BMW", "1 Series"),
              ("Audi", "TT"), ("Porsche", "Panamera")}
_NO_SALOON = {("Audi", "A5"), ("Audi", "A7"), ("BMW", "4 Series"), ("Audi", "A1"), ("BMW", "1 Series"), ("Audi", "TT")}
_SUV = re.compile(r"^SUV")


def add_shape(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    t = _text(out).str.lower()
    shape = pd.Series(None, index=out.index, dtype=object)
    for name, pat in _SHAPES:
        shape[shape.isna() & t.str.contains(pat, regex=True)] = name
    field = out["body_type"].astype(object).map(_FIELD) if "body_type" in out.columns else pd.Series(None, index=out.index)
    pair = pd.Series(list(zip(out["manufacturer"], out["model_line"])), index=out.index)
    field = field.mask(field.eq("estate") & pair.isin(_NO_ESTATE)).mask(field.eq("saloon") & pair.isin(_NO_SALOON))
    suv = out["segment"].astype(str).str.contains(_SUV)
    shape = shape.fillna(field)
    # an SUV is either the normal body or the sloping one (GLC Coupé, Q3 Sportback, Evoque Cabriolet)
    shape = shape.mask(suv & shape.isin(["estate", "saloon", "hatch", "van"]), "suv")
    shape = shape.mask(suv & shape.eq("sportback"), "coupe")
    out["shape"] = shape.fillna("unknown")
    return out
