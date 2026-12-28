"""
Link price listings from any dataset to the car catalog (line → phase → engine).

A listing only has to say make, model line, year, power and fuel; the catalog
then supplies what the dataset left out. Three levels:

    line    the model line exists in the catalog for this make
    phase   one of its dated facelift phases covers the registration year (±1)
    engine  a catalog engine of that line and phase has the same power (±3%,
            at least ±3 hp) and the same fuel family

The engine level is only used when it is unambiguous: if every matching engine
has the same displacement, the listing gets it (`cat_liters`). If the matches
disagree (a 150 hp diesel in a Golf can be a 1.6 or a 2.0 depending on year),
the size stays unknown rather than guessed.
"""
from pathlib import Path
import re

import numpy as np
import pandas as pd

REF_DIR = Path(__file__).resolve().parents[1] / "data" / "reference"
CAT_DIR = REF_DIR / "catalog"

YEAR_GRACE = 1        # registration can trail the phase by a year (stock, late registration)
HP_TOL_PCT = 0.03     # catalog and listings round kW → PS differently
HP_TOL_MIN = 3

# catalog fuel names → the listing vocabulary (same as the UI lookup builder)
CATALOG_FUEL = {
    "Gasoline": "Gasoline", "Diesel": "Diesel", "Electric": "Electric",
    "Hybrid Gasoline": "Electric/Gasoline", "Mild Hybrid": "Electric/Gasoline", "Hybrid": "Electric/Gasoline",
    "Plug-in Hybrid": "Electric/Gasoline", "Mild Hybrid Diesel": "Electric/Diesel", "Hybrid Diesel": "Electric/Diesel",
    "Liquefied Petroleum Gas (LPG)": "LPG", "Natural Gas": "CNG", "Ethanol": "Ethanol",
}
# sellers file mild hybrids as plain petrol and LPG conversions as LPG, so the
# match is on the engine underneath: petrol, diesel or electric
FUEL_FAMILY = {
    "Gasoline": "petrol", "Electric/Gasoline": "petrol", "LPG": "petrol", "CNG": "petrol", "Ethanol": "petrol",
    "Diesel": "diesel", "Electric/Diesel": "diesel", "Electric": "electric",
}


def load_catalog_engines(merge_lines: bool = False) -> pd.DataFrame:
    # the same repaired engines the form offers (src/engine_specs.py): the source stores the RS 5's 2.9 as 2,984 cc,
    # and before 2026-11-11 that filled "3.0 L" into Germany 2023 RS 5 listings, which have no engine size
    from .engine_specs import load_fixed_engines
    e = load_fixed_engines(merge_lines)
    e.loc[e["size_contested"], "liters"] = np.nan  # label and stored size disagree; better no size than a guess
    e["fuel"] = e["fuel_type"].map(CATALOG_FUEL)
    e["family"] = e["fuel"].map(FUEL_FAMILY)
    e.loc[e["family"] == "electric", "liters"] = np.nan
    e["year_from"] = e["phase_start"]
    e["year_to"] = e["phase_end"].fillna(2100)
    return e


def _line_key(make: pd.Series, line: pd.Series) -> pd.Series:
    return make.astype(str).str.lower() + "|" + line.astype(str).str.lower()


def _squash(s: str) -> str:
    """'RAV 4' / 'RAV4', "cee'd" / 'Ceed', 'T-Roc' / 'T Roc' → one spelling."""
    return re.sub(r"[^a-z0-9]+", "", str(s).lower())


class LineResolver:
    """(make, taxonomy line, listing model name) → the catalog's spelling of the line.
    Order: hand aliases (data/reference/listing_aliases.csv, first match wins) →
    exact → spacing/punctuation-insensitive → the catalog's own name cleaner.
    Unresolvable names keep the taxonomy line. Training and the API share it."""

    def __init__(self):
        lines = pd.read_csv(CAT_DIR / "lines.csv", usecols=["make", "model_line"])
        self.exact = set(zip(lines["make"], lines["model_line"]))
        self.squashed = {(m, _squash(l)): l for m, l in zip(lines["make"], lines["model_line"])}
        aliases = pd.read_csv(REF_DIR / "listing_aliases.csv")
        self.aliases = [(m, re.compile(p, re.I), l) for m, p, l in
                        zip(aliases["make"], aliases["pattern"], aliases["model_line"])]
        self.cache = {}

    def _find(self, make, name):
        if (make, name) in self.exact:
            return name
        return self.squashed.get((make, _squash(name)))

    def __call__(self, make, line, model) -> str:
        key = (make, line, model)
        if key not in self.cache:
            self.cache[key] = self._resolve(make, line, model)
        return self.cache[key]

    def _resolve(self, make, line, model):
        from .catalog import map_model
        hit = next((l for m, p, l in self.aliases if m == make and p.fullmatch(str(model).strip())), None)
        if hit is not None:
            return hit
        for cand in (line, model):
            hit = self._find(make, cand)
            if hit is None:
                try:
                    hit = self._find(make, map_model(make, str(cand))[0])
                except Exception:
                    hit = None
            if hit is not None:
                return hit
        return line


def resolve_lines(df: pd.DataFrame) -> pd.DataFrame:
    """Rename model lines to the catalog's spelling where the taxonomy name isn't in
    the catalog ('RAV 4' → 'RAV4', 'Rapid/Spaceback' → 'Rapid'). The form sends catalog
    names, so training data must use them too. Segments are re-read afterwards."""
    from .taxonomy import segment_lookup, segment_of
    resolve = LineResolver()
    out = df.copy()
    out["model_line"] = [resolve(*t) for t in zip(out["manufacturer"], out["model_line"], out["model"])]
    seg = segment_lookup()
    out["segment"] = [segment_of(seg, b, l) for b, l in zip(out["manufacturer"], out["model_line"])]
    return out


def link_listings(df: pd.DataFrame, merge_lines: bool = False) -> pd.DataFrame:
    """Adds cat_line, cat_phase (bool), engine_link ("matched" / "ambiguous" /
    "no match" / "no power" / "electric") and cat_liters. Needs manufacturer,
    model_line, year, engine_hp, fuel_type."""
    out = df.copy()
    key = _line_key(out["manufacturer"], out["model_line"])

    lines = pd.read_csv(CAT_DIR / "lines.csv", usecols=["make", "model_line"])
    out["cat_line"] = key.isin(set(_line_key(lines["make"], lines["model_line"])))

    phases = pd.read_csv(CAT_DIR / "phases.csv", usecols=["make", "model_line", "phase_start", "phase_end"])
    phases["key"] = _line_key(phases["make"], phases["model_line"])
    spans = {k: list(zip(g["phase_start"], g["phase_end"].fillna(2100))) for k, g in phases.groupby("key")}
    out["cat_phase"] = [any(s - YEAR_GRACE <= y <= e + YEAR_GRACE for s, e in spans.get(k, ()))
                        for k, y in zip(key, out["year"])]

    eng = load_catalog_engines(merge_lines)
    eng["key"] = _line_key(eng["make"], eng["model_line"])
    by_line = {k: g[["year_from", "year_to", "power_hp", "fuel", "family", "liters"]].to_numpy()
               for k, g in eng.groupby("key")}

    family = out["fuel_type"].map(FUEL_FAMILY)
    # NaN never equals itself, so blanks get placeholder values to work as dict keys
    combos = pd.DataFrame({"key": key, "year": out["year"], "hp": out["engine_hp"].fillna(-1.0),
                           "fuel": out["fuel_type"].fillna(""), "family": family.fillna("")})
    uniq = combos.drop_duplicates()
    result = {}
    for k, y, hp, fuel, fam in uniq.itertuples(index=False):
        if fam == "electric":
            result[(k, y, hp, fuel, fam)] = ("electric", np.nan)
            continue
        if not np.isfinite(hp) or hp <= 0:
            result[(k, y, hp, fuel, fam)] = ("no power", np.nan)
            continue
        arr = by_line.get(k)
        if arr is None:
            result[(k, y, hp, fuel, fam)] = ("no match", np.nan)
            continue
        tol = max(hp * HP_TOL_PCT, HP_TOL_MIN)
        ok = ((arr[:, 0] - YEAR_GRACE <= y) & (y <= arr[:, 1] + YEAR_GRACE)
              & (np.abs(arr[:, 2].astype(float) - hp) <= tol))
        if fam:
            ok &= arr[:, 4] == fam
            exact = ok & (arr[:, 3] == fuel)
            if exact.any():
                ok = exact
        sizes = {float(v) for v in arr[ok, 5] if v == v}
        if not ok.any() or not sizes:
            result[(k, y, hp, fuel, fam)] = ("no match", np.nan)
        elif len(sizes) == 1:
            result[(k, y, hp, fuel, fam)] = ("matched", sizes.pop())
        else:
            result[(k, y, hp, fuel, fam)] = ("ambiguous", np.nan)

    res = [result[t] for t in combos.itertuples(index=False, name=None)]
    out["engine_link"] = [r[0] for r in res]
    out["cat_liters"] = [r[1] for r in res]
    return out


def link_summary(linked: pd.DataFrame, by: str | None = None) -> pd.DataFrame:
    """Share of listings linked at each level (overall or per group)."""
    g = linked.assign(
        line=linked["cat_line"], phase=linked["cat_phase"],
        engine=linked["engine_link"] == "matched",
        ambiguous=linked["engine_link"] == "ambiguous",
        no_match=linked["engine_link"] == "no match",
        electric=linked["engine_link"] == "electric",
    )
    cols = ["line", "phase", "engine", "ambiguous", "no_match", "electric"]
    if by is None:
        s = g[cols].mean().to_frame().T
        s.insert(0, "rows", len(g))
        return s
    s = g.groupby(by)[cols].mean()
    s.insert(0, "rows", g.groupby(by).size())
    return s.sort_values("rows", ascending=False)
