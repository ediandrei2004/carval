"""
The car catalog's engines with the source's typos repaired, shared by the form's engine lists
(scripts/build_eu_ui_lookup.py) and training, which fills missing engine sizes from the catalog (src/catalog_link.py).
One repair in one place, so the form and the price model agree on what an engine is.

    from src.engine_specs import load_fixed_engines
    engines = load_fixed_engines()   # catalog engines.csv + phase dates, with `liters`, `cylinders`, `fuel_type` repaired
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd

CAT_DIR = Path(__file__).resolve().parents[1] / "data" / "reference" / "catalog"

# the catalog's own fuel names -> petrol / diesel / electric
FUEL_FAMILY = {"Gasoline": "petrol", "Hybrid Gasoline": "petrol", "Mild Hybrid": "petrol", "Hybrid": "petrol",
               "Plug-in Hybrid": "petrol", "Liquefied Petroleum Gas (LPG)": "petrol", "Natural Gas": "petrol",
               "Ethanol": "petrol", "Diesel": "diesel", "Mild Hybrid Diesel": "diesel", "Hybrid Diesel": "diesel",
               "Electric": "electric"}

# what a catalog label says about the engine itself: "2.9L V6 TFSI quattro tiptronic 8AT AWD (450 HP)"
# "2.9L", "3.0i", "2.0d"; not BMW's "xDrive3.5d", which is a model code for a 3.0
LABEL_SIZE = re.compile(r"(?<![A-Za-z])(\d{1,2}\.\d)\s*(?:L|i|d)(?![a-z])", re.IGNORECASE)
LABEL_CYL = re.compile(r"(?<![A-Za-z0-9])(?:V|W|VR|I)(\d{1,2})(?![0-9])")
# gearbox, drive and power words, removed to get the engine's own name ("340i", "2.0l tdi", "35 tfsi")
LABEL_NOISE = re.compile(
    r"\(.*?\)|(?<![A-Za-z0-9])(?:\d{1,2}\s*-?\s*(?:MT|AT|speed)|CVT|DCT|DSG|S[ -]?tronic|ti?p?t?ronic|steptronic|PDK|"
    r"quattro|xDrive|sDrive|4MOTION|4MATIC\+?|4x4|AWD|FWD|RWD|4WD|2WD)(?![A-Za-z0-9])",
    re.IGNORECASE)


def _majority(values: pd.Series):
    """The value most rows agree on, or None when there's no clear winner (a tie, or nothing known)."""
    counts = values.dropna().value_counts()
    if counts.empty or (len(counts) > 1 and counts.iat[0] == counts.iat[1]):
        return None
    return counts.index[0]


def fix_engine_specs(e: pd.DataFrame) -> pd.DataFrame:
    """Repair the catalog source's typos in engine size, cylinders and fuel.

    The label is trusted over a stored size that's clearly a typo: a Passat "2.0L TDI (170 HP)" stored as 1,598 cc
    made a fake 1.6 diesel. Small gaps are usually marketing sizes, so same-engine rows vote there instead (the RS 5's
    "2.9L V6" stored once as 2,984 cc still comes out 2.9; the Clio's "1.2 16V" stays its real 1.1). Without a size or cylinder count in the label
    ("340i", "35 TSFI"), rows of the same engine name and power vote, inside the same line and phase only; a dead
    tie goes to about 0.5 L per cylinder (the 340i is stored as both 1,998 and 2,998 cc). A fuel family (petrol /
    diesel / electric) that disagrees with a clear majority of the same engine is replaced too (a "2.8L V6" Passat
    stored as diesel). Labels that are wrong themselves (the catalog calls the S 600 a "V8") aren't caught.
    Adds `liters` and `engine_name`; `e.attrs["fixed"]` counts the repairs."""
    e = e.copy()
    cylinders_raw = e["cylinders"].copy()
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
    # Labels use marketing sizes ("1.2 16V" is 1,149 cc, Audi's "3.2 FSI" 3,123 cc, the Mustang "5.0" 4,951 cc), while
    # the listings record the real displacement. So the label only wins over a clear typo (0.15 L or more apart);
    # a 0.1 gap goes to what the stored sizes of the same engine agree on: real sizes stay (1.1, 3.1, 4.9) and the
    # RS 5's 2,984 cc typo still loses to its other rows' 2,894 cc (same-name rows vote across phases here)
    same_name = [e["make"], e["engine_name"], e["hp_r"]]
    voted_by_name = sizes.groupby(same_name, group_keys=False)[["liters", "cylinders"]].apply(size_vote)
    typo = (label_liters - stored_liters).abs() >= 0.15
    small_gap = label_liters.notna() & ~typo & stored_liters.notna()
    e["liters"] = (label_liters.where(typo | stored_liters.isna())
                   .fillna(voted_by_name.where(small_gap))
                   .fillna(voted_size).fillna(label_liters).fillna(stored_liters))
    # Either side of a big gap can be the wrong one: the Passat's stored 1,598 cc is a copy of its 1.6 TDI's, but the
    # Ferrari 360's "4.0L" label is wrong (3,586 cc) and so is the ix20's "1.6L" (1,396 cc). The form goes with the
    # label (it fixes the visible errors); training doesn't fill a size from a contested row (src/catalog_link.py).
    # Except when no engine could have the stored size: the TT RS's "2.5L (400 HP)" stored as 480 cc, an Astra 1.2
    # as 119 cc, a Saxo 1.0 as 354 cc. Under 0.6 L, or over 250 hp per litre (road cars top out near 210), the
    # stored number is the typo for sure, so the label stands and training may fill it (4 of 164 contested rows;
    # before this the Germany 2023 TT RS listings got 0.5 L)
    impossible = stored_liters.notna() & ((stored_liters < 0.6) | (e["power_hp"] / stored_liters > 250))
    e["size_contested"] = (typo & ~impossible).fillna(False)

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
                        "cylinders": int(((e["cylinders"] != cylinders_raw) & cylinders_raw.notna()).sum()),
                        "fuel": int(fix.sum())}
    return e.drop(columns=["hp_r", "vote_era"])


# the source keeps the ordinary European Focus under "Focus US" and only the ST / RS under "Focus"
LINE_MERGE = {("Ford", "Focus US"): "Focus"}


def load_fixed_engines(merge_lines: bool = False) -> pd.DataFrame:
    """The catalog's engines with phase end dates and repaired specs (engines between 30 and 2,000 HP).
    `merge_lines` (eu_v10) puts lines the source split in two back together."""
    e = pd.read_csv(CAT_DIR / "engines.csv")
    ph = pd.read_csv(CAT_DIR / "phases.csv", usecols=["make", "model_line", "phase_start", "phase_end"])
    e = e.merge(ph, on=["make", "model_line", "phase_start"], how="left")
    e = e[e["power_hp"].between(30, 2000)].copy()
    if merge_lines:
        for (make, line), into in LINE_MERGE.items():
            e.loc[(e["make"] == make) & (e["model_line"] == line), "model_line"] = into
    return fix_engine_specs(e)
