"""
Draft a segment for every catalog model line from its dimensions, so the
segment table covers all 80 catalog brands, not just the ~25 in our listings.

Rules, in order (first match wins):
  1. name keywords      pickups, vans and MPVs (tall like SUVs; size can't tell them apart)
  2. hypercar brands    brand tier 6 -> SUPER
  3. low cars           height <= 1385 mm (<= 1430 for tier-5 brands; lower for older eras):
                        <= 1.24 m -> SUPER, long (>= 4.55 m) -> GT, 600+ hp -> SUPER, else SPORTS
  4. SUVs               height >= 1500 mm AND height/length >= 0.325 AND length >= 4 m
                        (tall for its length: excludes EVs on batteries, big limousines,
                        tall city cars) -> SUV-B ... SUV-F by length; ultra-luxury -> SUV-F
  5. everything else    A ... F by length (mainstream brands: D below 5.05 m, C below 4.72 m)

Cars grew over the decades (a 1997 Alfa 156 at 4.43 m was mid-size), so length
is era-adjusted: +12 mm per year that the line's recent phases predate 2018.
Dimensions = median over the line's engines from its last 8 years of phases.
Hand-set segments are never overwritten. Confidence is "low" when the adjusted
length is within 60 mm of a size boundary or the line has no dimensions.

Validated against the hand-set rows before drafting (agreement printed).

Usage:
    python -m src.segments   -> data/reference/model_lines.csv (adds auto rows)
                                reports/segment_review.csv (low-confidence auto rows)
"""
from pathlib import Path
import re

import numpy as np
import pandas as pd

from .taxonomy import REF_DIR, load_brand_tiers

REPORTS_DIR = Path("reports")
MARGIN = 60
CAR_BOUNDS = [3700, 4100, 4520, 4800, 5050]
CAR_LABELS = ["A", "B", "C", "D", "E", "F"]
SUV_BOUNDS = [4350, 4650, 4900, 5150]
SUV_LABELS = ["SUV-B", "SUV-C", "SUV-D", "SUV-E", "SUV-F"]

_KW = {
    "PICKUP": r"hilux|ranger|navara|l ?200|triton|d-max|amarok|x-class|musso|gladiator|f-?150|tundra|tacoma|"
              r"bt-50|b series|hoggar|jumbuck|raider|santa cruz|"
              r"alaskan|fullback|landtrek|pick-?up|titan|frontier|colorado|silverado|rexton sports|actyon sports",
    "VAN": r"transit|tourneo|vito|sprinter|citan|kangoo|trafic|master|berlingo|partner|rifter|jumpy|expert|"
           r"jumper|boxer|ducato|dobl[oò]|\bscudo\b|talento|fiorino|qubo|combo|vivaro|movano|proace|hiace|crafter|"
           r"caddy|transporter|multivan|nv200|nv300|nv400|primastar|interstar|townstar|dokker|"
           r"\bh-1\b|staria|starex|daily|vaneo|viano|etp3",
    "MPV": r"scenic|sc[eé]nic|espace|touran|sharan|galaxy|s-max|c-max|b-max|zafira|meriva|picasso|spacetourer|"
           r"verso|carens|lodgy|jogger|multipla|ulysse|\b80[67]\b|alhambra|previa|odyssey|sienna|carnival|sedona|"
           r"\bidea\b|modus|golf plus|sportsvan|\bix20\b|venga|evalia|stream|fr-v|mazda ?5|premacy|\bc8\b|"
           r"avantime|active tourer|gran tourer|v-class|eqv|\bt-class\b|eqt|b-class|"
           r"roomster|tepee|picnic|prius\+|prius v|\b500l\b|almera tino|serena|prairie|\bmatrix\b|trajet|"
           r"joice|rondo|sintra|evasion|id\. ?buzz|biante|shuttle|mobilio|ertiga|\bapv\b|innova|livina|\bnv\b",
}
_ULTRA_LUXURY = {"Rolls-Royce", "Bentley", "Lamborghini", "Ferrari", "Aston Martin", "Maybach", "McLaren"}
_NEIGHBOURS = {("C", "D"), ("D", "E"), ("E", "F"), ("A", "B"), ("B", "C"), ("SPORTS", "GT"), ("GT", "SUPER"),
               ("SPORTS", "SUPER"), ("SUV-B", "SUV-C"), ("SUV-C", "SUV-D"), ("SUV-D", "SUV-E"),
               ("SUV-E", "SUV-F"), ("B", "SUV-B"), ("C", "SUV-C"), ("MPV", "VAN")}


def _line_dims(engines: pd.DataFrame) -> pd.DataFrame:
    last = engines.groupby(["make", "model_line"])["phase_start"].transform("max")
    recent = engines[engines["phase_start"] >= last - 8]
    d = (recent.groupby(["make", "model_line"])
               .agg(length=("length_mm", "median"), height=("height_mm", "median"),
                    width=("width_mm", "median"), hp_max=("power_hp", "max"),
                    era=("phase_start", "median"))
               .reset_index())
    d["length_adj"] = d["length"] + 12 * (2018 - d["era"]).clip(lower=0)
    return d


def classify(make: str, line: str, length, height, hp_max, tier, raw_length=None, era=None) -> tuple[str, str]:
    """length = era-adjusted length; raw_length = measured length; era = median phase year."""
    name = f"{make} {line}".lower()
    if make == "Volkswagen" and "california" in name:
        return "VAN", "high"                        # the camper (Ferrari also has a California)
    for seg, pat in _KW.items():
        if re.search(pat, name):
            return seg, "high"
    tier = 2 if pd.isna(tier) else tier
    if tier >= 6:
        return "SUPER", "high"
    if pd.isna(length) or pd.isna(height):
        return "unknown", "low"
    hp = 0 if pd.isna(hp_max) else hp_max
    raw = length if raw_length is None or pd.isna(raw_length) else raw_length
    years_before = 0 if era is None or pd.isna(era) else max(2018 - era, 0)
    # cars were lower too: a 1990 hatchback at 1.36 m isn't a sports car
    low_cut = (1430 if tier >= 5 else 1385) - 2.5 * years_before
    if height <= low_cut:
        if height <= 1240 and hp >= 400:
            return "SUPER", "high"                  # mid-engine supercars sit ~1.2 m: F8, SF90, Huracan
                                                    # (small roadsters are low too: MX-5, 124, S660)
        if raw >= 4550:
            return "GT", "high"                     # long front-engine coupes: DB11, 8 Series, Roma
        return ("SUPER" if hp >= 600 else "SPORTS"), "high"
    if make in _ULTRA_LUXURY and height >= 1550:
        return "SUV-F", "high"                      # Cullinan, Bentayga, Urus, Purosangue, DBX
    if height >= 1500 and height / raw >= 0.325 and raw >= 4000:
        bounds, labels = SUV_BOUNDS, SUV_LABELS
    else:
        bounds, labels = CAR_BOUNDS, CAR_LABELS
    seg = labels[int(np.searchsorted(bounds, length, side="right"))]
    if tier <= 3 and seg in {"E", "F"} and length < 5050:
        seg = "D"                                   # Mondeo, Passat, Superb-size mainstream cars
    if tier <= 3 and seg == "D" and length < 4720:
        seg = "C"                                   # mainstream C-sedans are 3-Series long (Octavia, Corolla)
    conf = "low" if min(abs(length - b) for b in bounds) < MARGIN else "high"
    return seg, conf


def run(write: bool = True):
    lines = pd.read_csv(REF_DIR / "catalog" / "lines.csv")
    engines = pd.read_csv(REF_DIR / "catalog" / "engines.csv")
    manual = pd.read_csv(REF_DIR / "model_lines.csv")
    if "segment_source" not in manual.columns:
        manual["segment_source"], manual["confidence"] = "manual", ""
    manual = manual[manual["segment_source"] == "manual"]
    tiers = load_brand_tiers().set_index("brand")["tier"]

    lines = lines[["make", "model_line"]].merge(_line_dims(engines), on=["make", "model_line"], how="left")
    res = [classify(m, l, le, h, hp, tiers.get(m), raw, era) for m, l, le, h, hp, raw, era in
           zip(lines["make"], lines["model_line"], lines["length_adj"], lines["height"], lines["hp_max"],
               lines["length"], lines["era"])]
    lines["auto_segment"] = [r[0] for r in res]
    lines["confidence"] = [r[1] for r in res]

    # validate against the hand-set rows
    chk = lines.merge(manual.rename(columns={"brand": "make"}), on=["make", "model_line"])
    chk = chk[chk["auto_segment"] != "unknown"]
    exact = (chk["auto_segment"] == chk["segment"]).to_numpy()
    near = np.array([(a, b) in _NEIGHBOURS or (b, a) in _NEIGHBOURS
                     for a, b in zip(chk["auto_segment"], chk["segment"])])
    print(f"[segments] validation on {len(chk)} hand-set lines: exact {exact.mean() * 100:.1f}%, "
          f"exact or neighbouring class {(exact | near).mean() * 100:.1f}%")
    far = chk[~(exact | near)]
    print(f"[segments] far misses ({len(far)}):")
    print(far[["make", "model_line", "segment", "auto_segment", "length", "length_adj", "height"]]
          .to_string(index=False))

    known = set(zip(manual["brand"], manual["model_line"]))
    new = lines[[(m, l) not in known for m, l in zip(lines["make"], lines["model_line"])]]
    add = pd.DataFrame({"brand": new["make"], "model_line": new["model_line"], "segment": new["auto_segment"],
                        "segment_source": "auto", "confidence": new["confidence"]})
    out = pd.concat([manual[["brand", "model_line", "segment", "segment_source", "confidence"]], add])
    out = out.sort_values(["brand", "model_line"])
    review = new[new["confidence"] == "low"][["make", "model_line", "auto_segment", "length", "length_adj",
                                               "height", "hp_max"]]
    if write:
        out.to_csv(REF_DIR / "model_lines.csv", index=False, encoding="utf-8")
        REPORTS_DIR.mkdir(exist_ok=True)
        review.to_csv(REPORTS_DIR / "segment_review.csv", index=False, encoding="utf-8-sig")
    print(f"[segments] {len(manual)} hand-set + {len(add)} auto rows "
          f"({(add['confidence'] == 'low').sum()} low-confidence -> reports/segment_review.csv); "
          f"{out['brand'].nunique()} brands")
    print(add["segment"].value_counts().to_string())
    return out


if __name__ == "__main__":
    run()
