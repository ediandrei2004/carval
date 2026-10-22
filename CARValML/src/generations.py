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
  - Changeover years: when the listing's registration month (`reg_month`) and the
    generation's launch month (`start_month`) are both known, a car registered
    before the launch keeps the previous generation (a Passat from March 2010 is a
    B6, one from December 2010 a B7). `facelift_month` works the same way. Without
    a month, the newer generation is assumed, as before.
  - An explicit choice wins: a `gen_choice` column (the form's generation chips,
    e.g. "B6") picks that generation of the line when it exists.
"""
import numpy as np
import pandas as pd

from .taxonomy import REF_DIR


MODELS_DIR = REF_DIR.parents[1] / "models"


def pinned_path(version_tag: str):
    """The generation table a trained model learned from (saved by train_eu next to the
    model), or None. Serving a model with a newer table would hand it generation values
    it never saw (a 2010 Passat jumped from EUR 6.7k to 8.2k when VW generations were
    added after eu_v6 was trained)."""
    p = MODELS_DIR / f"model_{version_tag}.generations.csv"
    return p if p.exists() else None


def load_generations(path=None) -> pd.DataFrame:
    g = pd.read_csv(path or REF_DIR / "generations.csv")
    for col in ["start_month", "facelift_month"]:          # older pinned tables lack the month columns
        if col not in g.columns:
            g[col] = np.nan
    g["electric"] = g["note"].fillna("").str.contains("electric", case=False)
    g = g.sort_values(["make", "model_line", "gen_start"])
    g["gen_index"] = g.groupby(["make", "model_line"]).cumcount() + 1
    return g


def _known(v) -> bool:
    return v is not None and not pd.isna(v)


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
    month = df["reg_month"] if "reg_month" in df.columns else pd.Series(np.nan, index=df.index)
    choice = df["gen_choice"] if "gen_choice" in df.columns else pd.Series(None, index=df.index)
    out = {k: [] for k in ["gen_code", "gen_index", "gen_start", "design_age", "facelift"]}
    for make, line, year, f, m, ch in zip(df["manufacturer"], df["model_line"], df["year"], fuel, month, choice):
        rows = by_line.get((make, line), [])
        is_ev = str(f) == "Electric"
        end = lambda r: 2026 if pd.isna(r["gen_end"]) else r["gen_end"]
        cands = [r for r in rows if r["gen_start"] <= year <= end(r)]
        # only while that generation was built (±1 year): a what-if slider can move the year past it
        chosen = [r for r in rows if isinstance(ch, str) and r["generation"] == ch
                  and r["gen_start"] - 1 <= year <= end(r) + 1]
        if chosen:
            cands = chosen
        if not pd.isna(m) and len(cands) > 1:
            # registered before a generation's launch month → not that generation yet
            launched = [r for r in cands if not (r["gen_start"] == year and _known(r.get("start_month"))
                                                  and m < r["start_month"])]
            cands = launched or cands
        g = _pick(cands, is_ev)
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
        fl, fm = g["facelift_year"], g.get("facelift_month")
        before_fl_month = year == fl and _known(fm) and not pd.isna(m) and m < fm
        out["facelift"].append(float(not pd.isna(fl) and year >= fl and not before_fl_month))
    res = df.copy()
    for k, v in out.items():
        res[k] = v
    return res
