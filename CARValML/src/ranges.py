"""
Price ranges: support buckets and conformal calibration, shared by training
(src/train_eu.py), the experiment (src/experiment_ranges.py) and the API.

The quantile model predicts q10, q25, q50, q75, q90 (log-price internally).
Two bands are calibrated with conformalized quantile regression (Romano et al.
2019): the 80% band (q10–q90) and the 50% band (q25–q75). For a band (lo, hi)
the score is s = max(log lo − log y, log y − log hi); the widening Q is the
ceil((n+1)·target)/n empirical quantile of s, and the calibrated band is
[lo·e^−Q, hi·e^Q]. Q is computed per support bucket and form completeness
(engine given or not), on data the model was not fit on.

Support = training listings of the same make, model line and variant tier
within ±2 model years. Buckets, thick to thin:
    200+ · 50-199 · 10-49 · 1-9 · 0 · unseen line · unseen brand
Less support never gets a narrower band (enforce_monotone).
"""
import math

import numpy as np

QUANTILES = [0.1, 0.25, 0.5, 0.75, 0.9]
BANDS = {"80": (0, 4, 0.8), "50": (1, 3, 0.5)}        # name → (lo column, hi column, target coverage)
BUCKETS = ["200+", "50-199", "10-49", "1-9", "0", "unseen line", "unseen brand"]
SCENARIOS = ["full form", "minimal form"]
MIN_CALIB_ROWS = 30
# eu_v10 also calibrates by the car's age: with one widening per support bucket, the 80% band held about
# 7 in 10 cars over 16 years old and 83% of nearly new ones (audit of 2026-12-28)
AGE_EDGES = [(0, 2), (3, 5), (6, 10), (11, 15), (16, 20), (21, 200)]
MIN_AGE_ROWS = 200


def age_label(age) -> str:
    age = max(float(age), 0) if age == age else 0
    return next(f"age {a}-{b}" if b < 200 else f"age {a}+" for a, b in AGE_EDGES if age <= b)


def widening(calib: dict, band: str, scen: str, bucket: str, age=None) -> float:
    """The Q of one car: by support and age where the model has it (eu_v10), else by support alone."""
    key = f"{band}|{scen}|{bucket}"
    return calib.get(f"{key}|{age_label(age)}", calib[key]) if age is not None else calib[key]


def support_table(frame) -> dict:
    """'make|line|tier' → {year: count} from the rows a model was fit on."""
    t = frame.groupby(["manufacturer", "model_line", "variant_tier", "year"]).size()
    out = {}
    for (mk, line, tier, year), n in t.items():
        out.setdefault(f"{mk}|{line}|{int(tier)}", {})[int(year)] = int(n)
    return out


def support_count(table: dict, make, line, tier, year) -> int:
    years = table.get(f"{make}|{line}|{int(tier)}", {})
    return sum(years.get(y, years.get(str(y), 0)) for y in range(int(year) - 2, int(year) + 3))


def support_bucket(table: dict, brands: set, lines: set, make, line, tier, year) -> str:
    if make not in brands:
        return "unseen brand"
    if f"{make}|{line}" not in lines:
        return "unseen line"
    n = support_count(table, make, line, tier, year)
    if n == 0:
        return "0"
    return "1-9" if n < 10 else "10-49" if n < 50 else "50-199" if n < 200 else "200+"


def known_sets(table: dict) -> tuple[set, set]:
    brands = {k.split("|")[0] for k in table}
    lines = {"|".join(k.split("|")[:2]) for k in table}
    return brands, lines


def sort_quantiles(q) -> np.ndarray:
    return np.sort(np.asarray(q, dtype=float), axis=1)      # guard against crossing quantiles


def band_scores(q: np.ndarray, y: np.ndarray, band: str) -> np.ndarray:
    lo, hi, _ = BANDS[band]
    ly = np.log1p(y)
    return np.maximum(np.log1p(q[:, lo]) - ly, ly - np.log1p(q[:, hi]))


def conformal_q(s: np.ndarray, target: float) -> float:
    n = len(s)
    if n == 0:
        return float("nan")
    # the ceil((n+1)·target)-th smallest score (np.quantile's "higher" picked one rank above it until eu_v9)
    k = min(math.ceil((n + 1) * target), n)
    return float(np.sort(np.asarray(s, dtype=float))[k - 1])


def enforce_monotone(calib: dict, band: str, scen: str) -> None:
    """'0' (line known, this version or these years never seen) counts as an
    unseen line; then each thinner bucket gets at least the thicker one's Q."""
    key = lambda b: f"{band}|{scen}|{b}"
    calib[key("0")] = max(calib[key("0")], calib[key("unseen line")])
    for thicker, thinner in zip(BUCKETS, BUCKETS[1:]):
        calib[key(thinner)] = max(calib[key(thinner)], calib[key(thicker)])


def calibrate(val_q: dict, val_y: np.ndarray, val_buckets: dict, unseen_scores: dict) -> dict:
    """val_q / val_buckets: per scenario. unseen_scores: {band: {'unseen line': [...], 'unseen brand': [...]}}
    (full-form scores from models that never saw those cars). Returns 'band|scenario|bucket' → Q."""
    calib = {}
    for band, (_, _, target) in BANDS.items():
        full_all = conformal_q(band_scores(val_q["full form"], val_y, band), target)
        for scen in SCENARIOS:
            s = band_scores(val_q[scen], val_y, band)
            overall = conformal_q(s, target)
            for bk in BUCKETS:
                if bk in ("unseen line", "unseen brand"):
                    ss = unseen_scores.get(band, {}).get(bk, [])
                    base = conformal_q(np.concatenate(ss), target) if len(ss) else overall
                    # without engine info the model knows less: add the measured minimal-form gap
                    calib[f"{band}|{scen}|{bk}"] = base + max(overall - full_all, 0.0) if scen == "minimal form" else base
                    continue
                sel = s[val_buckets[scen] == bk]
                calib[f"{band}|{scen}|{bk}"] = conformal_q(sel, target) if len(sel) >= MIN_CALIB_ROWS else overall
            enforce_monotone(calib, band, scen)
    return calib


def calibrate_ages(calib: dict, val_q: dict, val_y: np.ndarray, buckets: np.ndarray, ages: np.ndarray) -> dict:
    """Adds 'band|scenario|bucket|age' keys to `calib`. A cell with MIN_AGE_ROWS val cars gets its own Q; a
    thinner one gets the larger of its bucket's Q and its age's Q. Cars of unseen lines and brands keep their
    leave-one-out widening, or their age's if that is larger. Thinner support never gets a narrower band."""
    lab = np.array([age_label(a) for a in ages])
    for band, (_, _, target) in BANDS.items():
        for scen in SCENARIOS:
            s = band_scores(val_q[scen], val_y, band)
            for a in dict.fromkeys(age_label(e[0]) for e in AGE_EDGES):
                of_age = lab == a
                if of_age.sum() < MIN_AGE_ROWS:
                    continue
                age_q, floor = conformal_q(s[of_age], target), -np.inf
                for bk in BUCKETS:
                    cell = s[of_age & (buckets == bk)]
                    base = calib[f"{band}|{scen}|{bk}"]
                    q = conformal_q(cell, target) if len(cell) >= MIN_AGE_ROWS else max(base, age_q)
                    floor = max(floor, q)
                    calib[f"{band}|{scen}|{bk}|{a}"] = floor
    return calib


def widen(q: np.ndarray, Q80, Q50) -> np.ndarray:
    """Apply per-row widenings to both bands; returns the 5 calibrated quantiles."""
    lq = np.log1p(q)
    out = lq.copy()
    out[:, 0] = lq[:, 0] - np.asarray(Q80, float)
    out[:, 4] = lq[:, 4] + np.asarray(Q80, float)
    out[:, 1] = lq[:, 1] - np.asarray(Q50, float)
    out[:, 3] = lq[:, 3] + np.asarray(Q50, float)
    out = np.sort(out, axis=1)                               # 50% band stays inside the 80% band
    return np.expm1(out)


def band_coverage(q: np.ndarray, y: np.ndarray, band: str) -> dict:
    lo, hi, _ = BANDS[band]
    if len(y) == 0:
        return {"n": 0, "coverage": float("nan"), "median_width_pct": float("nan")}
    inside = (y >= q[:, lo]) & (y <= q[:, hi])
    width = (q[:, hi] - q[:, lo]) / q[:, 2]
    return {"n": int(len(y)), "coverage": float(inside.mean() * 100), "median_width_pct": float(np.median(width) * 100)}


def deal_verdict(asking: float, q: np.ndarray) -> dict:
    """q = one row of calibrated quantiles [q10, q25, q50, q75, q90]."""
    q10, q25, q50, q75, q90 = (float(x) for x in q)
    diff_pct = (asking - q50) / q50 * 100
    if asking < q10:
        verdict, note = "suspiciously low", "Far below what similar cars ask. Check history, damage and paperwork."
    elif asking < q25:
        verdict, note = "good deal", "Below the typical range for this car."
    elif asking <= q75:
        verdict, note = "fair", "Within the typical range for this car."
    elif asking <= q90:
        verdict, note = "overpriced", "Above the typical range. There may be room to negotiate."
    else:
        verdict, note = "far above market", "Well above what similar cars ask."
    return {"verdict": verdict, "difference_pct": round(diff_pct, 1), "note": note}
