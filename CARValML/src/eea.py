"""
EU new-car registrations from the European Environment Agency (EEA), used to learn which engines were really sold in
Europe in which years (src/eea.py fetch + scripts/build_eu_ui_lookup.py).

Source: "Monitoring of CO2 emissions from passenger cars" (Regulation (EU) 2019/631), every new car registered in the
EU each year, with make (Mk), commercial name (Cn), fuel (Ft), engine size (Ec, cm3), power (Ep, kW) and country (MS).
Licence: CC BY 4.0, copyright holder DG CLIMA, published by the EEA. Credit: "Contains data from the European
Environment Agency (EEA), Monitoring of CO2 emissions from passenger cars, CC BY 4.0."

Two ways in, because the EEA offers different things per year:
  2010-2018  official CSV files with registration counts, downloaded by hand into data/raw/eea/ (see CLAUDE.md)
  2019-2025  the EEA's Discodata SQL service. It answers plain SELECT DISTINCT queries, but its firewall rejects
             counting (COUNT/SUM, and even lowercase "select"), so instead of counts we keep the number of countries
             an engine was registered in that year: a typo shows up in one country, a real engine in many.

Usage (from CARValML/):
    .venv\\Scripts\\python.exe -m src.eea fetch      # German brands, every Discodata table -> data/raw/eea/disco/<table>__<spelling>.csv
    .venv\\Scripts\\python.exe -m src.eea build      # files + extracts -> data/processed/eea_engines.csv (engine x year)
"""
import csv
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "eea"
API = "https://discodata.eea.europa.eu/sql"
HEADERS = {"User-Agent": "CARVal-thesis-research/1.0"}
PAGE = 5000
PAUSE = 1.0  # seconds between requests, to be polite to a free public service

# Discodata tables (names from the EEA catalogue records); "co2cars" holds 2010-2022, 2025 is provisional
TABLES = {"2010-2022": "[CO2Emission].[latest].[co2cars]",
          "2023": "[CO2Emission].[latest].[co2cars_2023Fv28]",
          "2024": "[CO2Emission].[latest].[co2cars_2024Fv30]",
          "2025": "[CO2Emission].[latest].[co2cars_2025Pv31]"}

# the EEA's make field is typed in by each country; these are the spellings seen for 2021 (rare ones carry few cars)
MAKE_SPELLINGS = {
    "Audi": ["AUDI", "AUDI SPORT"],
    "BMW": ["BMW", "BMW i", "BMW M", "ALPINA"],
    "Mercedes-Benz": ["MERCEDES-BENZ", "MERCEDES BENZ", "MERCEDES", "MERCEDES - BENZ", "MERCEDES -BENZ",
                      "MERCEDES-AMG", "MERCEDES AMG"],
    "Opel": ["OPEL", "Opel / Vauxhall"],
    "Porsche": ["PORSCHE"],
    "Volkswagen": ["VOLKSWAGEN", "VW", "VOLKSWAGEN VW", "VOLKSWAGEN, VW", "VOLKSWAGEN,VW", "VOLKSWAGEN. VW",
                   "VOLKSWAGEN AG", "VOLKSWAGEN V W", "VOLKSWAGEN  VW"],
}
COLUMNS = ["Year", "Cn", "Ft", "Ec (cm3)", "Ep (KW)", "MS"]


def query(sql: str, page: int = 1) -> list[dict]:
    """One page of a Discodata query. SQL keywords must be uppercase: the firewall rejects "select"."""
    for attempt in range(4):
        r = requests.get(API, params={"query": sql, "p": page, "nrOfHits": PAGE}, headers=HEADERS, timeout=600)
        if r.status_code == 200:
            data = r.json()
            if data.get("errors"):
                raise RuntimeError(f"Discodata error: {data['errors']}")
            return data["results"]
        if r.status_code == 403:
            raise RuntimeError("Discodata's firewall refused the query (403); not retrying")
        time.sleep(10 * (attempt + 1))
    r.raise_for_status()
    return []


def fetch_make(table: str, spelling: str) -> list[dict]:
    """Every distinct (year, name, fuel, size, power, country) for one make spelling in one table.

    The query keeps the one shape the firewall was seen to accept ("WHERE Mk = ... AND Cn LIKE ..."); adding a year
    filter, or naming Mk in the column list, got it refused."""
    cols = ", ".join(f"[{c}]" if " " in c else c for c in COLUMNS)
    sql = f"SELECT DISTINCT {cols} FROM {TABLES[table]} WHERE Mk = '{spelling}' AND Cn LIKE '%'"
    rows, page = [], 1
    while True:
        got = query(sql, page)
        rows += got
        if len(got) < PAGE:
            break
        page += 1
        time.sleep(PAUSE)
    return rows


def fetch() -> None:
    """One file per table and make spelling (data/raw/eea/disco/), saved as soon as it arrives, so a refusal or a
    dropped connection only costs that one spelling. Refused spellings are listed and skipped."""
    folder = RAW / "disco"
    folder.mkdir(parents=True, exist_ok=True)
    refused = []
    for table in TABLES:
        for make, spellings in MAKE_SPELLINGS.items():
            for spelling in spellings:
                out = folder / f"{table}__{re.sub(r'[^A-Za-z0-9]+', '_', spelling)}.csv"
                if out.exists():
                    continue
                try:
                    got = fetch_make(table, spelling)
                except RuntimeError as err:
                    refused.append(f"{table} {spelling}: {err}")
                    print(f"  {table} {spelling}: REFUSED, skipped", flush=True)
                    time.sleep(PAUSE * 5)
                    continue
                with open(out, "w", encoding="utf-8", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=["make", "Mk", *COLUMNS])
                    w.writeheader()
                    w.writerows({"make": make, "Mk": spelling, **{c: r.get(c) for c in COLUMNS}} for r in got)
                print(f"  {table} {spelling}: {len(got):,} rows", flush=True)
                time.sleep(PAUSE)
    print("refused:", refused or "none", flush=True)


MAKE_OF = {s.upper(): make for make, spellings in MAKE_SPELLINGS.items() for s in spellings}


def _german(mk: pd.Series) -> pd.Series:
    return mk.fillna("").str.strip().str.upper().map(MAKE_OF)


def _encoding(path: Path) -> str:
    """The files change encoding by year: plain (2010-2014), UTF-8 with a byte-order mark (2015), UTF-16 (2016)."""
    if path.suffix == ".zip":
        import zipfile
        with zipfile.ZipFile(path) as z:
            start = z.open(z.namelist()[0]).read(4)
    else:
        start = path.open("rb").read(4)
    if start[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return "utf-16"
    if start[:3] == b"\xef\xbb\xbf":
        return "utf-8-sig"
    return "latin-1"


def load_files(paths: list[Path] | None = None) -> pd.DataFrame:
    """2010-2018 from the official CSV files: one row per (year, make, name, fuel, size, power) with registrations
    (sum of r) and the number of countries. Column names change case between years; 2010 has no power column."""
    want = {"ms": "MS", "mk": "Mk", "cn": "Cn", "ft": "Ft", "ec (cm3)": "Ec (cm3)", "ep (kw)": "Ep (KW)", "r": "R"}
    keys = ["Year", "make", "Cn", "Ft", "Ec (cm3)", "Ep (KW)", "MS"]
    parts = []
    for path in paths or sorted(RAW.glob("20[01][0-9]_*")):
        year = int(path.name[:4])
        opener = {"compression": "zip"} if path.suffix == ".zip" else {}
        enc = _encoding(path)
        first = next(iter(pd.read_csv(path, sep="\x01", nrows=1, header=None, encoding=enc, **opener)[0]))
        sep = "\t" if "\t" in first else ";" if first.count(";") > first.count(",") else ","
        header = [c.strip().strip('"') for c in first.split(sep)]
        cols = {c: want[c.lower()] for c in header if c.lower() in want}
        chunks = pd.read_csv(path, sep=sep, usecols=lambda c: c.strip().strip('"') in cols, encoding=enc,
                             chunksize=500_000, dtype=str, quotechar='"', on_bad_lines="skip", **opener)
        for ch in chunks:
            ch = ch.rename(columns=lambda c: cols[c.strip().strip('"')])
            ch["make"] = _german(ch["Mk"])
            ch = ch[ch["make"].notna()]
            ch["R"] = pd.to_numeric(ch["R"], errors="coerce").fillna(1) if "R" in ch else 1.0
            ch["Year"] = year
            for c in ("Ep (KW)", "Ec (cm3)"):
                ch[c] = pd.to_numeric(ch[c], errors="coerce") if c in ch else np.nan
            # total each chunk right away: from 2017 the files have one row per car
            parts.append(ch.groupby(keys, dropna=False)["R"].sum().reset_index())
        print(f"  {path.name}: read", flush=True)
    df = pd.concat(parts, ignore_index=True)
    out = df.groupby(keys, dropna=False).agg(cars=("R", "sum")).reset_index()
    out["source"] = "files"
    return out


def load_disco() -> pd.DataFrame:
    """2019-2025 from the Discodata extracts: one row per country, no counts (`cars` stays empty)."""
    parts = [pd.read_csv(p, dtype={"Cn": str, "Ft": str, "MS": str}) for p in sorted((RAW / "disco").glob("*.csv"))]
    df = pd.concat(parts, ignore_index=True)
    df = df[df["Year"] >= 2019].drop_duplicates(["Year", "make", "Cn", "Ft", "Ec (cm3)", "Ep (KW)", "MS"])
    df["cars"] = np.nan
    df["source"] = "discodata"
    return df.drop(columns=["Mk"])


FUEL = {"PETROL": "Gasoline", "PETROL/ELECTRIC": "Electric/Gasoline", "DIESEL": "Diesel",
        "DIESEL/ELECTRIC": "Electric/Diesel", "ELECTRIC": "Electric", "LPG": "LPG", "NG": "CNG",
        "NG-BIOMETHANE": "CNG", "CNG": "CNG", "BIOMETHANE": "CNG", "E85": "Ethanol", "ETHANOL": "Ethanol"}
PROCESSED = ROOT / "data" / "processed" / "eea_engines.csv"


def build() -> pd.DataFrame:
    """One row per (make, model line, version level, fuel, size, power, year): registrations where the files have
    them (2010-2018), and the number of EU countries the engine was registered in. Written to
    data/processed/eea_engines.csv for the lookup builder."""
    df = pd.concat([load_files(), load_disco()], ignore_index=True)
    match = NameMatcher()
    names = df[["make", "Cn"]].drop_duplicates()
    found = [match(a, b) for a, b in zip(names["make"], names["Cn"])]
    names["line"], names["tier"] = [f[0] for f in found], [f[1] for f in found]
    df = df.merge(names, on=["make", "Cn"], how="left")
    matched = df["line"].notna()
    print(f"name matching: {matched.mean():.1%} of rows, "
          f"{df.loc[matched, 'cars'].sum() / df['cars'].sum():.1%} of registrations (2010-2018)", flush=True)
    df = df[matched].copy()
    df["fuel"] = df["Ft"].fillna("").str.strip().str.upper().map(FUEL)
    df["hp"] = (pd.to_numeric(df["Ep (KW)"], errors="coerce") * 1.35962).round()
    df["liters"] = (pd.to_numeric(df["Ec (cm3)"], errors="coerce") / 1000).round(1)
    df = df[df["fuel"].notna() & df["hp"].between(40, 2000)]
    df.loc[df["fuel"] == "Electric", "liters"] = np.nan
    keys = ["make", "line", "tier", "fuel", "liters", "hp", "Year"]
    out = (df.groupby(keys, dropna=False)
             .agg(cars=("cars", lambda s: s.sum(min_count=1)), countries=("MS", "nunique"),
                  names=("Cn", lambda s: " | ".join(s.value_counts().index[:3].astype(str))))
             .reset_index().rename(columns={"Year": "year"}))
    out["tier"] = out["tier"].astype(int)
    PROCESSED.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(RAW_TABLE, index=False)
    print(f"{len(out):,} engine-years -> {RAW_TABLE}", flush=True)
    return clean(out)


RAW_TABLE = ROOT / "data" / "processed" / "eea_engines_raw.csv"
REJECTED = ROOT / "data" / "processed" / "eea_engines_rejected.csv"
COMBUSTION = {"Gasoline", "Diesel", "LPG", "CNG", "Ethanol"}
MAX_HP_PER_LITER = {"Diesel": 140, "default": 215}  # M550d quad-turbo 133 HP/L; A 45 S 210 HP/L


def clean(raw: pd.DataFrame | None = None) -> pd.DataFrame:
    """Sense-check every EU engine-year against what its model line can be, from the catalog:
    - power within 90%-110% of the line's catalog range (an A5 is 136-450 HP, so a "96 HP" or "560 HP" A5 is a typo)
    - engine size no bigger than the line's biggest catalog engine + 0.15 L (an A5 never had more than a 4.2)
    - power per litre a road car can have: diesel up to 140 HP/L, petrol up to 215 (a "2.0 diesel 286 HP" A5 is
      the 3.0 TDI 286 with a mistyped size)
    - a year inside the line's catalog years, +/- 1
    Hybrids and electric cars aren't checked (the EU records only a hybrid's combustion power) and lines the catalog
    has no engines for are kept as they are. Rejected rows go to eea_engines_rejected.csv with the reason, so nothing
    disappears silently; the clean table is eea_engines.csv."""
    raw = pd.read_csv(RAW_TABLE) if raw is None else raw
    cat = pd.read_csv(ROOT / "data" / "reference" / "catalog" / "engines.csv")
    phases = pd.read_csv(ROOT / "data" / "reference" / "catalog" / "phases.csv",
                         usecols=["make", "model_line", "phase_start", "phase_end"])
    label_l = cat["label"].str.extract(r"(\d{1,2}\.\d)\s*L", expand=False).astype(float)
    cat["liters"] = label_l.fillna((cat["displacement_cc"] / 1000).round(1))
    cat = cat[cat["power_hp"].between(30, 2000)]
    bounds = cat.groupby(["make", "model_line"]).agg(hp_min=("power_hp", "min"), hp_max=("power_hp", "max"),
                                                     liters_max=("liters", "max"))
    years = phases.groupby(["make", "model_line"]).agg(y_from=("phase_start", "min"),
                                                       y_to=("phase_end", lambda s: s.max() if s.notna().all() else np.nan))
    t = raw.merge(bounds.join(years, how="outer"), left_on=["make", "line"], right_index=True, how="left")
    checked = t["fuel"].isin(COMBUSTION) & t["hp_min"].notna()
    per_liter = t["hp"] / t["liters"]
    limit = t["fuel"].map(MAX_HP_PER_LITER).fillna(MAX_HP_PER_LITER["default"])
    reasons = pd.Series("", index=t.index)
    # the catalog's range can be incomplete (it has no Vito 136/163 HP, no BMW 216d 1.5 116 HP, no Grandland 2.0
    # diesel), so an engine registered in 10+ countries or 1,000+ cars a year is real and outranks the catalog's range;
    # only the power-per-litre limit, which is physics rather than catalog, still applies to it
    widespread = (t["countries"] >= 10) | (t["cars"].fillna(0) >= 1000)
    for mask, why in [
        (~widespread & (t["hp"] < 0.9 * t["hp_min"]), "power below the line's range"),
        (~widespread & (t["hp"] > 1.1 * t["hp_max"]), "power above the line's range"),
        (~widespread & (t["liters"] > t["liters_max"] + 0.15), "engine bigger than any the line had"),
        (per_liter > limit, "more power per litre than a road engine of that fuel makes"),
        (~widespread & (t["year"] < t["y_from"] - 1), "year before the line was built"),
        (~widespread & (t["year"] > t["y_to"] + 1), "year after the line ended"),
    ]:
        hit = checked & mask.fillna(False)
        reasons[hit] = reasons[hit].where(reasons[hit] == "", reasons[hit] + "; ") + why
    # and, for every fuel, a volume rule: an engine registered in one country only is as likely a typo as a car, even
    # with hundreds of cars (2017: 426 "A5 2.0 petrol 378 HP" from one country's mistyped engine sizes)
    thin = t["countries"] < 2
    reasons[thin] = reasons[thin].where(reasons[thin] == "", reasons[thin] + "; ") + "registered in one country only"
    bad = reasons != ""
    cols = list(raw.columns)
    hp_range = (t.loc[bad, "hp_min"].map("{:.0f}".format, na_action="ignore") + "-"
                + t.loc[bad, "hp_max"].map("{:.0f}".format, na_action="ignore"))
    rejected = t.loc[bad, cols].assign(reason=reasons[bad], line_hp_range=hp_range, line_max_liters=t.loc[bad, "liters_max"])
    clean_t = t.loc[~bad, cols]
    clean_t.to_csv(PROCESSED, index=False)
    rejected.sort_values(["make", "line", "year", "hp"]).to_csv(REJECTED, index=False)
    print(f"sense check: kept {len(clean_t):,}, rejected {len(rejected):,} engine-years "
          f"({rejected['cars'].sum():,.0f} of {raw['cars'].sum():,.0f} counted registrations) -> {PROCESSED}, {REJECTED}",
          flush=True)
    return clean_t


_MAKE_WORDS = re.compile(r"\b(AUDI|BMW|MERCEDES|BENZ|MERCEDES-BENZ|VOLKSWAGEN|VW|OPEL|VAUXHALL|PORSCHE)\b")
_MB_CLASS = re.compile(r"\b(?:CLASSE|CLASE|KLASSE|CLASS|KLASA|TRIDA|TŘÍDA)[ -]+([A-Z]{1,3})\b|\b([A-Z]{1,3})[ -](?:CLASSE|CLASE|KLASSE|CLASS|KLASA)\b")


class NameMatcher:
    """EEA commercial name ("A5 SPORTBACK", "320D XDRIVE", "C 220 BLUETEC", "CLASSE A") -> catalog model line and
    version level, through the same rules the price model uses for listings (taxonomy.line_and_variant) and the
    catalog's spelling resolver. Returns (None, None) when no catalog line fits."""

    def __init__(self):
        from .catalog_link import LineResolver
        self.resolver = LineResolver()
        self.cache = {}

    def _candidates(self, make: str, cn: str) -> list[str]:
        t = _MAKE_WORDS.sub(" ", cn.upper())
        t = t.split("/")[0]  # "CORSA / 1.4 / 16V"
        if make == "Mercedes-Benz":
            # "AMG GLA 45", "AMG A 45 S": AMG first; the rules expect "GLA 45 AMG" (but "AMG GT" is a model of its own)
            t = re.sub(r"^\s*AMG\s+(?!GT\b)(.*)$", r"\1 AMG", t.strip(" -"))
            hit = _MB_CLASS.search(t)
            if hit:
                letter = hit.group(1) or hit.group(2)
                return ["ML" if letter == "M" else letter]  # "CLASSE M" is the M-Class, listed as ML
            t = re.sub(r"^([A-Z]{1,3})(\d{2,3})", r"\1 \2", t.strip())  # "E220" -> "E 220"
        tokens = re.sub(r"[,.;:()]", " ", t).split()
        if not tokens:
            return []
        if make == "Volkswagen" and "UP" in tokens:  # "MOVE UP", "HIGH UP", "TAKE UP" are up! trims
            return ["up!"]
        if make == "BMW":
            if len(tokens) > 1 and tokens[0] == "M" and re.match(r"^\d{3}", tokens[1]):
                tokens = ["M" + tokens[1]] + tokens[2:]  # "M 550D XDRIVE"
            hit = re.match(r"^(\d)ER$", tokens[0])  # "3ER REIHE"
            if hit:
                return [f"{hit.group(1)} Series"]
            hit = re.match(r"^(M?\d)(\d{2})[A-Z]*$", tokens[0])  # "320D", "M340I"
            if hit:
                return [hit.group(1) + hit.group(2)]
            if tokens[0] in {"M2", "M3", "M4", "M5", "M6", "M8"} or re.match(r"^(X\d|Z\d|I\d|IX\d?)$", tokens[0]):
                first = tokens[0].replace("I", "i", 1) if tokens[0][0] == "I" else tokens[0]
                rest = [first + " M"] if len(tokens) > 1 and tokens[1] == "M" else []
                return rest + [first]
        out = []
        for n in (3, 2, 1):  # longest name first: "GOLF SPORTSVAN" before "GOLF"
            if len(tokens) >= n:
                # as typed (Audi's rules want "RS 6", "SQ5") and title case (catalog spellings like "Golf Sportsvan")
                spaced, joined = " ".join(tokens[:n]), "".join(tokens[:n])
                out += [spaced, joined, spaced.title(), joined.title()]
        out.append(" ".join(tokens))  # the whole name, so a badge further on still counts ("A 45 S 4MATIC+ AMG")
        return list(dict.fromkeys(out))

    def __call__(self, make: str, cn) -> tuple[str | None, int | None]:
        key = (make, cn)
        if key not in self.cache:
            self.cache[key] = self._match(make, str(cn) if isinstance(cn, str) else "")
        return self.cache[key]

    def _match(self, make, cn):
        """The longest spelling that resolves sets the line; the version level is the highest any spelling of the
        name gives for that line ("RS 6 AVANT" resolves to A6 at level 0, its spelling "RS6" says level 2)."""
        from .taxonomy import line_and_variant
        line, tiers = None, []
        for cand in self._candidates(make, cn):
            got, tier = line_and_variant(make, cand, cn)
            found = self.resolver(make, got, cand)
            if (make, found) not in self.resolver.exact:
                continue
            line = line or found
            if found == line:
                tiers.append(int(tier))
        return (line, max(tiers)) if line else (None, None)


if __name__ == "__main__":
    {"fetch": fetch, "build": build, "clean": clean}[sys.argv[1]]()
