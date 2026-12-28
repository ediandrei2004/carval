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
BORROW_YEARS = 3       # a facelift phase without measurements takes the phase before it


def size_table() -> dict:
    """line key -> rows of [phase_start, phase_end, variant_tier, *SIZE_COLS, is_electric]."""
    eng = load_catalog_engines(merge_lines=True)
    eng["ev"] = eng["family"].eq("electric").astype(float)
    eng["key"] = _line_key(eng["make"], eng["model_line"])
    eng["phase_end"] = eng["phase_end"].fillna(2100)
    return {k: g[["phase_start", "phase_end", "variant_tier"] + SIZE_COLS + ["ev"]].to_numpy(float)
            for k, g in eng.groupby("key")}


def add_size(df: pd.DataFrame, table: dict | None = None) -> pd.DataFrame:
    """`table`: a preloaded size_table() (the API passes one)."""
    table = size_table() if table is None else table
    key = _line_key(df["manufacturer"], df["model_line"])
    # a missing fuel counts as "not electric" only when the line has no electric version to confuse it with
    fuel = df["fuel_type"].astype(object) if "fuel_type" in df.columns else pd.Series(None, index=df.index)
    ev = fuel.eq("Electric").astype(float).where(fuel.notna() & fuel.ne("unknown"), -1.0)
    # how far back a phase without measurements may borrow: never past the start of the car's own generation
    since = df["gen_start"].fillna(-1.0) if "gen_start" in df.columns else pd.Series(-1.0, index=df.index)
    combos = pd.DataFrame({"key": key, "year": df["year"], "tier": df["variant_tier"].fillna(0), "ev": ev, "since": since})
    out = {}
    for k, y, t, e, g in combos.drop_duplicates().itertuples(index=False):
        arr = table.get(k)
        val = [np.nan] * len(SIZE_COLS)
        if arr is not None and y == y:
            if e >= 0 and (arr[:, -1] == e).any():      # a petrol GLB never gets the electric one's weight
                arr = arr[arr[:, -1] == e]
            if g < 0:
                back = BORROW_YEARS
            else:
                back = min(max(y - g, 0), 2 * BORROW_YEARS)
            now, near = [(arr[:, 0] - s <= y) & (y <= arr[:, 1] + s) for s in (0, YEAR_GRACE)]
            past = (arr[:, 0] <= y) & (y <= arr[:, 1] + back)
            for i in range(len(SIZE_COLS)):             # each measure from the closest rows that have it
                col = arr[:, 3 + i]
                has = np.isfinite(col)
                for on in (now, near, past):
                    for same in (arr[:, 2] == t, np.ones(len(arr), bool)):
                        pick = on & same & has
                        if pick.any():
                            val[i] = float(np.median(col[pick]))
                            break
                    if val[i] == val[i]:
                        break
        out[(k, y, t, e, g)] = val
    vals = np.array([out[r] for r in combos.itertuples(index=False, name=None)], float)
    df = df.copy()
    for i, c in enumerate(SIZE_COLS):
        df[c] = vals[:, i]
    df["hp_per_ton"] = df["engine_hp"] / df["curb_weight_kg"] * 1000
    return df
