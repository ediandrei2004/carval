"""
Listings filed under the wrong model, corrected by hand (eu_v10, 2026-12-23).

607 ads name another model of the brand in their title (data/processed/wrong_model_review.csv).
On Germany 2023 rows the title is often the wrong half, so the title alone proves nothing: a
row is corrected only when the engine (power, fuel, year) or the price backs the title. The
corrections, with the reason, are in data/reference/model_fixes.csv (id, correct_model); the
rest stay as filed.
"""
import pandas as pd

from .taxonomy import REF_DIR

PATH = REF_DIR / "model_fixes.csv"


def rebuild(rows: pd.DataFrame, rules: int) -> pd.DataFrame:
    """Everything the loaders derive from make + model, worked out again for these rows."""
    from .catalog_link import link_listings, resolve_lines
    from .generation_detection import extract_model_family
    from .generations import assign_generations
    from .taxonomy import apply_taxonomy
    out = link_listings(assign_generations(resolve_lines(apply_taxonomy(rows, rules=rules))), merge_lines=True)
    out["model_family"] = [extract_model_family(a, b) for a, b in zip(out["manufacturer"], out["model"])]
    de = out["source"] == "de2023"                     # its engine sizes only ever come from the catalog
    out.loc[de, "engine_liters"] = out.loc[de, "cat_liters"]
    return out


def relabel(df: pd.DataFrame, names: pd.Series, rules: int) -> pd.DataFrame:
    """Give the rows of `names` (index of df -> model name) another model, with everything derived from it."""
    if names.empty:
        return df.copy()
    hit = df.index.isin(names.index)
    rows = df[hit].copy()
    rows["model"] = names.reindex(rows.index)
    new = rebuild(rows, rules)
    out = df.copy()
    for c in ["model", "model_line", "variant_tier", "segment", "model_family", "gen_code", "gen_index", "gen_start",
              "design_age", "facelift", "cat_line", "cat_phase", "engine_link", "cat_liters", "engine_liters"]:
        out.loc[hit, c] = new[c]
    return out


def apply(df: pd.DataFrame, rules: int) -> pd.DataFrame:
    fixes = pd.read_csv(PATH).set_index("id")["correct_model"]
    out = relabel(df, df["id"].map(fixes).dropna(), rules)
    out.attrs["model_fixes"] = int(df["id"].isin(fixes.index).sum())
    return out
