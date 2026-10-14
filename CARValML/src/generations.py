"""
Assign each listing its real generation from data/reference/generations.csv
(hand-drafted chassis codes, cross-checked against the catalog by
src/check_generations.py).

Adds, per listing:
    gen_code      "A5 F5", "3 Series E90" … ("unknown" when not drafted)
    gen_index     1, 2, 3 … order of the generation within its model line
    gen_start     first year of the generation
    design_age    year - gen_start: how old the design was when the car was built
    facelift      1 if built at or after the generation's facelift year

Rules:
  - Overlapping generations (e.g. E92 coupe until 2013 vs F30 from 2012) → the
    newer one, except that an electric listing prefers a generation whose note
    says "electric" and a combustion listing avoids it (Macan 95B vs Macan EV).
  - Registration lag: a car registered up to one year after production ended,
    or one year before the generation's start, still gets that generation.
"""
import numpy as np
import pandas as pd

from .taxonomy import REF_DIR


def load_generations() -> pd.DataFrame:
    g = pd.read_csv(REF_DIR / "generations.csv")
    g["electric"] = g["note"].fillna("").str.contains("electric", case=False)
    g = g.sort_values(["make", "model_line", "gen_start"])
    g["gen_index"] = g.groupby(["make", "model_line"]).cumcount() + 1
    return g


def _pick(cands: list, is_ev: bool):
    if not cands:
        return None
    if len(cands) > 1:
        pref = [c for c in cands if c["electric"] == is_ev]
        cands = pref or cands
    return max(cands, key=lambda c: c["gen_start"])


def assign_generations(df: pd.DataFrame, gens: pd.DataFrame | None = None) -> pd.DataFrame:
    """gens: a preloaded load_generations() table (the API passes one to avoid re-reading the CSV)."""
    gens = load_generations() if gens is None else gens
    by_line = {}
    for r in gens.to_dict("records"):
        by_line.setdefault((r["make"], r["model_line"]), []).append(r)

    fuel = df["fuel_type"] if "fuel_type" in df.columns else pd.Series("", index=df.index)
    out = {k: [] for k in ["gen_code", "gen_index", "gen_start", "design_age", "facelift"]}
    for make, line, year, f in zip(df["manufacturer"], df["model_line"], df["year"], fuel):
        rows = by_line.get((make, line), [])
        is_ev = str(f) == "Electric"
        end = lambda r: 2026 if pd.isna(r["gen_end"]) else r["gen_end"]
        g = _pick([r for r in rows if r["gen_start"] <= year <= end(r)], is_ev)
        if g is None:      # registration lag on either side
            g = _pick([r for r in rows if end(r) < year <= end(r) + 1 or year == r["gen_start"] - 1], is_ev)
        if g is None:
            out["gen_code"].append("unknown")
            for k in ["gen_index", "gen_start", "design_age", "facelift"]:
                out[k].append(np.nan)
            continue
        out["gen_code"].append(f"{line} {g['generation']}")
        out["gen_index"].append(g["gen_index"])
        out["gen_start"].append(g["gen_start"])
        out["design_age"].append(max(year - g["gen_start"], 0))
        fl = g["facelift_year"]
        out["facelift"].append(float(not pd.isna(fl) and year >= fl))
    res = df.copy()
    for k, v in out.items():
        res[k] = v
    return res
