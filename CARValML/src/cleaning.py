"""
Row cleaning for eu_v8 and later (audit reports/audit_eu_v7_2026-11-11.md, findings 4, 7, 9, 10).

The loaders only ever filtered price 500-500k, mileage < 500k and year ≥ 1980. That let
through asking prices that are not the car's price: an A7 2020 at EUR 420,000 (a typo),
a "Testinserat AS24 - kein Verkauf" A1 at 100,000, Land Rovers whose price equals their
mileage, and "Motorschaden" / "nicht fahrbereit" cars at 600. 58 such rows in the eu_v7
test set alone carried 1.5% of its MAE. Every rule here is applied to ALL splits before
anything is scored, and every dropped row is written to a review CSV with the rule and
the evidence, so nothing disappears silently.

    repair_power         hp of 1-5 ("110 kW / 150 CV" parsed as 1) → unknown
    split_unused_stock   brand-new list-price ads → data/processed/new_prices.csv (a
                         reference table for a future depreciation feature), pre-registered
                         cars dropped; demo and ex-rental cars stay (zero median residual)
    clean_frame          the plausibility rules below; dropped rows → data/processed/<tag>_dropped_rows.csv

Plausibility rules, in the order they are logged (a row is counted under its first hit):
    test ad                      "Testinserat", "nicht zum Verkauf", "not for sale"
    pre-registered               AutoScout24 is_preregistered (dealer stock, never sold as used)
    price equals mileage         36 raw rows per source where one field was typed in the other
    registered after snapshot    AutoScout24 registration dates after the scrape date (114)
    new car with used mileage    age 0 with > 60,000 km, age 1 with > 100,000 km: the
                                 registration date is not the first one (a "2025" E 270 CDI
                                 with 367,000 km)
    old car with no mileage      ≤ 100 km at age ≥ 3 (a 0 km Taycan 2021, a "1 km" 911 of 2006)
    damaged / parts / export     a keyword in the ad title (both sources) or description
                                 (AutoScout24) AND a price under half the comparable median.
                                 The keyword alone is not proof: dealers write "we also buy
                                 cars with Motorschaden", and a 997 whose engine was replaced
                                 under warranty mentions its old Motorschaden at EUR 62,000.
                                 Measured: 37-47% of keyword rows sit under half the median.
    price 4x off comparables     price above 4x or below 1/4 of the median of comparable
                                 listings (same make, line, variant tier, year and power
                                 within ±7%, at least 10 of them). Grouping by tier and power
                                 is what keeps performance collectibles: an E46 M3 CSL is
                                 compared with other M3s, not with EUR 4,000 320d's, and the
                                 221 M3s over EUR 80k in the frame are all kept. Ordinary
                                 cars kept as collector's items are exempt on the high side:
                                 15+ years old with under 60,000 km, or sold as "Youngtimer",
                                 "Sammler", "Unikat", "1 of 333" (45 of the 293 high-side rows
                                 were these: a Passat W8 with 33,500 km at 16x its line's
                                 median, a New Beetle with 9,568 km, an SL 70 AMG). On the
                                 eu_v7 test set the live model disagreed by more than 2x
                                 with 72 of the 87 rows the rule flagged before the
                                 exemption, and the 15 it agreed with were nearly all such
                                 old low-mileage cars.
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd

PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"

# the day each snapshot was taken (the AutoScout24 file is autoscout24_dataset_20251108.csv);
# a first registration after it cannot be right
SNAPSHOT_DATES = {"as24": "2025-11-08"}

RATIO_LIMIT = 4.0            # "price 4x off comparables"
KEYWORD_RATIO = 0.5          # keyword rows are dropped under half the comparable median
MIN_COMPARABLES = 10
HP_BAND = 1.15               # comparable power: hp within one 15% band (±7%)
MAX_KM_AGE0, MAX_KM_AGE1 = 60_000, 100_000
# "price under half of similar cars" (eu_v9, 2026-12-05): same make, line, tier, year and mileage band (and
# power band when there are enough), at least CHEAP_MIN_COMPARABLES of them, worth CHEAP_MIN_EUR or more.
# Found with the user's RS 5 search: 2018 RS 5s at EUR 20-27k among EUR 55k ones (financing teasers, damaged or
# fake ads, the ones a buyer scrolls past). The EUR 10k floor keeps worn old cars: a EUR 1,150 C-Class from 2000
# is believable, and dropping those would push old cars' prices up, where the model is already too high.
CHEAP_RATIO = 0.5
CHEAP_MIN_EUR = 10_000
CHEAP_MIN_COMPARABLES = 8
# "price over twice similar cars" (eu_v10): the same comparison upwards (a 2018 RS 5 at EUR 129,900). The power
# must be known and match, or a base car is compared with a stronger one, and collector's items are exempt.
PRICEY_RATIO = 2.0
KM_BANDS = [-1, 30e3, 60e3, 100e3, 150e3, 200e3, 300e3, 1e9]

# all lowercase; the texts are lowercased before matching
KEYWORDS = {
    "test ad": r"testinserat|test ?anzeige|nicht zum verkauf|not for sale",
    "not driveable": (
        r"motorschaden|motor ?schaden|getriebeschaden|motordefekt|motor ?defekt|getriebe ?defekt|"
        r"nicht fahrbereit|nicht fahrt[uü]chtig|springt nicht an|motor sitzt fest|motor kaputt|"
        r"turboschaden|non marciante|motore (?:rotto|fuso|da rifare|guasto)|cambio (?:rotto|guasto)|"
        r"ne roule pas|ne d[ée]marre pas|moteur (?:hs|cass[ée]|mort)|bo[iî]te (?:hs|cass[ée]e?)|"
        r"motor (?:kapot|defect)|motorschade|niet rijdbaar|engine (?:damage|failure|broken)|"
        r"gearbox (?:damage|failure|broken)|motor (?:roto|averiado|gripado)"),
    "parts or project": (
        r"ersatzteiltr[aä]ger|teiletr[aä]ger|teilespender|schlachtfest|bastlerfahrzeug|f[uü]r bastler|"
        r"an bastler|bastlerauto|for parts|spare parts only|per ricambi|solo ricambi|pour pi[èe]ces|"
        r"voor onderdelen|para piezas|restaurationsobjekt|restoration project|projet de restauration"),
    "export only": (
        r"nur (?:f[uü]r )?(?:den )?export|only (?:for )?export|export only|exportpreis|export ?prijs|"
        r"solo (?:per )?export|uniquement (?:pour l'?)?export|prix export|exportfahrzeug"),
    # titles only: AutoScout24 descriptions say "non accidentée" / "mai incidentata" far more
    # often than the opposite (1,191 hits, median price ratio 0.98: no signal)
    "accident damage": r"unfallschaden|unfallwagen|unfallfahrzeug|hagelschaden|totalschaden|incidentat[oa]\b|schadewagen",
}
_KW = {k: re.compile(v) for k, v in KEYWORDS.items()}
DAMAGE_RULES = ["not driveable", "parts or project", "export only", "accident damage"]
# a car sold as a collector's item is priced above its line's median on purpose
COLLECTOR = re.compile(
    r"youngtimer|oldtimer|sammler|liebhaber|unikat|klassiker|collector|collezion|da collezione|"
    r"\b1 of \d|nummer \d+ von|\d+ (?:of|von) \d+\b|neuzustand|museum|h[- ]?kennzeichen|rarit[äa]t")
COLLECTOR_AGE, COLLECTOR_KM = 15, 60_000


def repair_power(df: pd.DataFrame) -> pd.DataFrame:
    """hp of 1-5 is a parse failure ("110 kW / 150 CV" → 1; 27 rows), not a power; the
    same rows have kW = hp, so both go to unknown rather than one being rebuilt from the other."""
    out = df.copy()
    bad = out["engine_hp"].notna() & (out["engine_hp"] <= 5)
    out.loc[bad, "engine_hp"] = np.nan
    if "engine_kw" in out.columns:
        out.loc[bad, "engine_kw"] = np.nan
    out.attrs["power_repaired"] = int(bad.sum())
    return out


def _flag(series: pd.Series) -> pd.Series:
    return series.astype(str).str.lower().isin(["true", "1", "1.0"])


def split_unused_stock(df: pd.DataFrame, new_prices_path: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Brand-new list-price ads (AutoScout24 `is_new`, 2,389 rows) are not used-car asking
    prices: they leave the frame and go to a reference table of new prices per make, line,
    tier, year and engine. Returns (frame without them, the new-price table)."""
    is_new = _flag(df["is_new"]) if "is_new" in df.columns else pd.Series(False, index=df.index)
    cols = ["id", "source", "listing_year", "country_code", "manufacturer", "model_line", "variant_tier",
            "segment", "gen_code", "model", "model_version", "year", "reg_month", "engine_hp", "engine_liters",
            "fuel_type", "transmission", "drivetrain", "body_type", "exterior_color", "mileage", "price", "price_net"]
    new = df.loc[is_new, [c for c in cols if c in df.columns]].sort_values(["manufacturer", "model_line", "year"])
    if new_prices_path is not None:
        new_prices_path.parent.mkdir(parents=True, exist_ok=True)
        new.to_csv(new_prices_path, index=False, encoding="utf-8-sig")
    return df[~is_new].copy(), new


def _comparable_median(df: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Median price and count of the row's comparables: same make, line, tier, year and power
    band; when fewer than MIN_COMPARABLES, the same make, line, tier and year without the
    power band. The tier is never dropped from the key: that is what keeps an E46 M3 CSL
    (tier 3, EUR 158k) away from the EUR 4k median of ordinary 2003 3 Series."""
    hp_band = (np.log(df["engine_hp"].clip(lower=20)) / np.log(HP_BAND)).round().fillna(-1)
    tight = df.groupby(["manufacturer", "model_line", "variant_tier", "year", hp_band])["price"]
    loose = df.groupby(["manufacturer", "model_line", "variant_tier", "year"])["price"]
    med_t, n_t = tight.transform("median"), tight.transform("size")
    med_l, n_l = loose.transform("median"), loose.transform("size")
    use_tight = n_t >= MIN_COMPARABLES
    return med_t.where(use_tight, med_l), n_t.where(use_tight, n_l)


def _keyword_hits(df: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """(rule name or None, evidence snippet) per row, from the title and the description."""
    title = df["model_version"].fillna("").astype(str).str.lower()
    desc = df["description"].fillna("").astype(str).str.lower() if "description" in df.columns else pd.Series("", index=df.index)
    rule = pd.Series(None, index=df.index, dtype=object)
    evidence = pd.Series("", index=df.index, dtype=object)
    for name in ["test ad"] + DAMAGE_RULES:
        pat = _KW[name]
        for text in (title, desc) if name != "accident damage" else (title,):
            hit = text.str.contains(pat, regex=True) & rule.isna()
            for i in df.index[hit]:
                m = pat.search(text[i])
                rule[i] = name
                evidence[i] = text[i][max(0, m.start() - 40): m.end() + 40].replace("\n", " ")
    return rule, evidence


def _similar_by_km(df: pd.DataFrame, same_power: bool = False) -> pd.Series:
    """Median price of similar cars in the same mileage band (CHEAP_* above), NaN when too few.
    `same_power`: only ever compare within the power band."""
    hp_band = (np.log(df["engine_hp"].clip(lower=20)) / np.log(HP_BAND)).round().fillna(-1)
    km_band = pd.cut(df["mileage"], KM_BANDS, labels=False)
    base = [df["manufacturer"], df["model_line"], df["variant_tier"], df["year"], km_band]
    tight, loose = df.groupby(base + [hp_band])["price"], df.groupby(base)["price"]
    med_t, n_t = tight.transform("median"), tight.transform("size")
    med_l, n_l = loose.transform("median"), loose.transform("size")
    if same_power:
        return med_t.where((n_t >= CHEAP_MIN_COMPARABLES) & df["engine_hp"].notna())
    return med_t.where(n_t >= CHEAP_MIN_COMPARABLES, med_l.where(n_l >= CHEAP_MIN_COMPARABLES))


def flag_implausible(df: pd.DataFrame, cheap_rule: bool = False, pricey_rule: bool = False) -> pd.DataFrame:
    """One row per listing that breaks a rule: id, rule (first hit), all_rules, evidence and
    the comparable median. Nothing is dropped here. `cheap_rule` adds "price under half of
    similar cars" (eu_v9+)."""
    med, n = _comparable_median(df)
    ratio = df["price"] / med
    kw_rule, evidence = _keyword_hits(df)
    reg = pd.to_datetime(df["registration_date"], errors="coerce") if "registration_date" in df.columns else pd.Series(pd.NaT, index=df.index)
    snapshot = df["source"].map(SNAPSHOT_DATES).map(pd.Timestamp)
    tight_ok = n >= MIN_COMPARABLES
    title = df["model_version"].fillna("").astype(str).str.lower()
    desc = df["description"].fillna("").astype(str).str.lower() if "description" in df.columns else pd.Series("", index=df.index)
    collectible = ((df["car_age"] >= COLLECTOR_AGE) & (df["mileage"] < COLLECTOR_KM)
                   | title.str.contains(COLLECTOR, regex=True) | desc.str.contains(COLLECTOR, regex=True))
    rules = {
        "test ad": kw_rule == "test ad",
        "pre-registered": _flag(df["is_preregistered"]) if "is_preregistered" in df.columns else pd.Series(False, index=df.index),
        "price equals mileage": df["price"] == df["mileage"],
        "registered after snapshot": reg.notna() & snapshot.notna() & (reg > snapshot),
        "new car with used mileage": ((df["car_age"] == 0) & (df["mileage"] > MAX_KM_AGE0))
                                     | ((df["car_age"] == 1) & (df["mileage"] > MAX_KM_AGE1)),
        "old car with no mileage": (df["mileage"] <= 100) & (df["car_age"] >= 3),
        "damaged / parts / export, priced under half": kw_rule.isin(DAMAGE_RULES) & tight_ok & (ratio < KEYWORD_RATIO),
        "price 4x off comparables": tight_ok & (((ratio > RATIO_LIMIT) & ~collectible) | (ratio < 1 / RATIO_LIMIT)),
    }
    if cheap_rule:
        similar = _similar_by_km(df)
        rules["price under half of similar cars"] = (similar >= CHEAP_MIN_EUR) & (df["price"] < CHEAP_RATIO * similar)
    if pricey_rule:
        same = _similar_by_km(df, same_power=True)
        rules["price over twice similar cars"] = ((same >= CHEAP_MIN_EUR) & (df["price"] > PRICEY_RATIO * same)
                                                  & ~collectible)
    hits = pd.DataFrame({k: v.fillna(False).astype(bool) for k, v in rules.items()}, index=df.index)
    any_hit = hits.any(axis=1)
    first = hits.idxmax(axis=1).where(any_hit)
    all_rules = hits.apply(lambda r: "; ".join(k for k, v in r.items() if v), axis=1)
    out = pd.DataFrame({
        "id": df["id"], "source": df["source"], "split": df.get("split", pd.Series("", index=df.index)),
        "rule": first, "all_rules": all_rules,
        "manufacturer": df["manufacturer"], "model_line": df["model_line"], "variant_tier": df["variant_tier"],
        "model": df["model"], "model_version": df["model_version"], "year": df["year"], "mileage": df["mileage"],
        "engine_hp": df["engine_hp"], "price": df["price"], "comparable_median": med.round(0),
        "price_ratio": ratio.round(3), "n_comparables": n,
        "evidence": evidence.where(kw_rule.notna(), ""),
    })
    return out[any_hit].copy()


def clean_frame(df: pd.DataFrame, log_path: Path | None = None, cheap_rule: bool = False,
                pricey_rule: bool = False) -> pd.DataFrame:
    """Drop the rows `flag_implausible` finds; write them to `log_path` for review. The
    counts per rule / split / source are kept in `out.attrs["dropped"]`."""
    flagged = flag_implausible(df, cheap_rule=cheap_rule, pricey_rule=pricey_rule)
    if log_path is not None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        flagged.sort_values(["rule", "source", "price_ratio"]).to_csv(log_path, index=False, encoding="utf-8-sig")
    out = df[~df["id"].isin(flagged["id"])].copy()
    out.attrs["dropped"] = {
        "total": int(len(flagged)),
        "by_rule": flagged["rule"].value_counts().to_dict(),
        "by_rule_source": {f"{r}|{s}": int(n) for (r, s), n in flagged.groupby(["rule", "source"]).size().items()},
        "by_split": flagged["split"].value_counts().to_dict() if "split" in flagged.columns else {},
    }
    return out
