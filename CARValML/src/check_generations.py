"""
Cross-check the hand-drafted generation table (data/reference/generations.csv)
against the catalog's dated phases (data/reference/catalog/phases.csv), which
come from an independent source. Only disagreements need human review.

Per drafted generation:
    confirmed     a catalog phase starts within ±1 year of gen_start
    draft only    no catalog phase near gen_start (check the year)
Per catalog phase (1990+), for lines that have drafted generations:
    explained     within ±1 year of a drafted gen_start or facelift
    catalog only  starts in a year the draft doesn't explain (a missed
                  facelift or generation, or a body style launched later)
Also: listing coverage of the drafted lines, and catalog lines with many
listings but no drafted generations.

Usage:
    python -m src.check_generations     -> reports/generation_check.csv
"""
from pathlib import Path

import pandas as pd

from .data_loading_eu import load_eu_data
from .taxonomy import REF_DIR, apply_taxonomy

REPORTS_DIR = Path("reports")
TOL = 1


def run():
    gen = pd.read_csv(REF_DIR / "generations.csv")
    ph = pd.read_csv(REF_DIR / "catalog" / "phases.csv")
    ph = ph[ph["phase_start"] >= 1990]
    makes = set(gen["make"])

    rows = []
    for (mk, line), g in gen.groupby(["make", "model_line"]):
        starts = ph[(ph["make"] == mk) & (ph["model_line"] == line)]["phase_start"].tolist()
        if not starts:
            for r in g.itertuples():
                rows.append({"make": mk, "model_line": line, "item": r.generation, "year": r.gen_start,
                             "status": "line not in catalog", "detail": ""})
            continue
        for r in g.itertuples():
            near = [s for s in starts if abs(s - r.gen_start) <= TOL]
            pre_1990 = r.gen_start < 1990
            status = "confirmed" if near else ("before 1990" if pre_1990 else "draft only")
            rows.append({"make": mk, "model_line": line, "item": r.generation, "year": r.gen_start,
                         "status": status, "detail": f"catalog phase starts: {sorted(set(starts))}"})
        events = list(g["gen_start"]) + list(g["facelift_year"].dropna().astype(int))
        for s in sorted(set(starts)):
            if not any(abs(s - e) <= TOL for e in events):
                rows.append({"make": mk, "model_line": line, "item": "(catalog phase)", "year": s,
                             "status": "catalog only", "detail": "not near any drafted generation or facelift"})
    res = pd.DataFrame(rows)

    # listings: does (line, year) fall inside a drafted generation?
    df = apply_taxonomy(load_eu_data())
    df = df[df["manufacturer"].isin(makes)]
    spans = {}
    for r in gen.itertuples():
        spans.setdefault((r.make, r.model_line), []).append((r.gen_start, 2026 if pd.isna(r.gen_end) else r.gen_end))
    df["covered"] = [any(a <= y <= b for a, b in spans.get((m, l), []))
                     for m, l, y in zip(df["manufacturer"], df["model_line"], df["year"])]
    missing = (df[~df["covered"]].groupby(["manufacturer", "model_line"])
                 .agg(listings=("year", "size"), years=("year", lambda s: sorted(set(s))[:8])))

    REPORTS_DIR.mkdir(exist_ok=True)
    res.to_csv(REPORTS_DIR / "generation_check.csv", index=False, encoding="utf-8-sig")
    print(res["status"].value_counts().to_string())
    print(f"\nlistings of {', '.join(sorted(makes))} inside a drafted generation: "
          f"{df['covered'].mean() * 100:.1f}% of {len(df):,}")
    print("\nnot covered (listings):")
    print(missing.sort_values("listings", ascending=False).head(15).to_string())
    print("\nneeds review:")
    print(res[res["status"].isin(["draft only", "catalog only", "line not in catalog"])]
          .to_string(index=False, max_colwidth=60))
    return res


if __name__ == "__main__":
    run()
