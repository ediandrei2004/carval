"""
How big and heavy a car is, from the catalog (eu_v10). Known from the identity alone
(make, line, version tier, year), so the minimal form has it too:

    length_mm, width_mm, height_mm, curb_weight_kg   median of the catalog engines of that line
                                                     (same version tier when there is one) in
                                                     the phase sold that year (+-1 year)
    hp_per_ton                                       engine_hp / weight; blanked together with
                                                     the engine, since it reveals the power

Test on val: reports/size_experiment.md and reports/eu_v10_candidates.md.
"""
import numpy as np
import pandas as pd

from .catalog_link import _line_key, load_catalog_engines

SIZE_COLS = ["length_mm", "width_mm", "height_mm", "curb_weight_kg"]
SIZE_FEATURES = SIZE_COLS + ["hp_per_ton"]
YEAR_GRACE = 1


def size_table() -> dict:
    """line key -> rows of [phase_start, phase_end, variant_tier, *SIZE_COLS]."""
    eng = load_catalog_engines()
    eng["key"] = _line_key(eng["make"], eng["model_line"])
    eng["phase_end"] = eng["phase_end"].fillna(2100)
    return {k: g[["phase_start", "phase_end", "variant_tier"] + SIZE_COLS].to_numpy(float)
            for k, g in eng.groupby("key")}


def add_size(df: pd.DataFrame, table: dict | None = None) -> pd.DataFrame:
    """`table`: a preloaded size_table() (the API passes one)."""
    table = size_table() if table is None else table
    key = _line_key(df["manufacturer"], df["model_line"])
    combos = pd.DataFrame({"key": key, "year": df["year"], "tier": df["variant_tier"].fillna(0)})
    out = {}
    for k, y, t in combos.drop_duplicates().itertuples(index=False):
        arr = table.get(k)
        val = [np.nan] * len(SIZE_COLS)
        if arr is not None and y == y:
            for grace in (0, YEAR_GRACE):
                on = (arr[:, 0] - grace <= y) & (y <= arr[:, 1] + grace)
                if on.any():
                    same = on & (arr[:, 2] == t)
                    pick = arr[same if same.any() else on, 3:]
                    val = [np.median(c[np.isfinite(c)]) if np.isfinite(c).any() else np.nan for c in pick.T]
                    break
        out[(k, y, t)] = val
    vals = np.array([out[r] for r in combos.itertuples(index=False, name=None)], float)
    df = df.copy()
    for i, c in enumerate(SIZE_COLS):
        df[c] = vals[:, i]
    df["hp_per_ton"] = df["engine_hp"] / df["curb_weight_kg"] * 1000
    return df
