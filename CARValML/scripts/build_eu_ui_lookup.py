"""
Build the frontend dropdown lookup from the EU (AutoScout24) dataset + catalog.

Output shape (carvalfrontend/components/CarForm.tsx):
  { manufacturer: { model_line: {
        segment, exterior_colors, interior_colors,
        variants: [ { name, tier, level, listings, years, data_years, engines,
                      transmissions, drivetrains } ] } } }

years = every year the variant was built (catalog ∪ listings), so a 2016
C-Class can be entered even though the data has only 2024-25 Mercedes;
data_years = years the model has actually seen.

Make → model line → variant → engine. Variants are the performance badges the
model knows (src/taxonomy.py: base / sport / performance / halo), named from the
catalog (S5, RS 5, M340i, C 63 AMG, 911 Turbo S ...); only variants that exist
in the listings are offered. Engine options are "2.0L 190HP" strings from the
structured columns; the API parses them back with regexes.

Also writes data/processed/line_variant_family.json: (make, line, tier) → the
most common old-style model_family in training data, which eu_v4 still uses
as a feature but the new form no longer asks for.

Usage (from CARValML/):
    .venv\\Scripts\\python.exe scripts\\build_eu_ui_lookup.py
    then copy data/processed/eu_valuation_lookup_ui.json to carvalfrontend/lib/valuation_lookup_ui.json
"""
import sys
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd

from src.data_loading_eu import load_eu_enriched
from src.taxonomy import REF_DIR, VARIANT_NAMES

OUTPUT_JSON = ROOT / "data" / "processed" / "eu_valuation_lookup_ui.json"
FAMILY_MAP_JSON = ROOT / "data" / "processed" / "line_variant_family.json"

MIN_ROWS_PER_LINE = 10
MIN_ROWS_PER_VARIANT = 5
MAX_ENGINES = 12
MAX_COLORS = 14
MAX_NAMES_PER_TIER = 6
_JUNK = {"nan", "none", "null", "other", "unknown"}


def _clean_values(series: pd.Series, max_items: int | None = None) -> list[str]:
    """Unique non-empty strings, most frequent first."""
    s = series.dropna().astype(str).str.strip()
    s = s[(s.str.len() > 0) & (~s.str.lower().isin(_JUNK))]
    values = list(s.value_counts().index)
    return values[:max_items] if max_items else values


def _engine_options(group: pd.DataFrame) -> list[str]:
    """'2.0L 190HP' strings from structured columns, most common first."""
    sub = group[["engine_liters", "engine_hp"]].dropna()
    sub = sub[(sub["engine_hp"] >= 30) & (sub["engine_hp"] <= 1500)
              & (sub["engine_liters"] >= 0.6) & (sub["engine_liters"] <= 9.0)]
    if sub.empty:
        return []
    labels = sub.apply(lambda r: f"{r['engine_liters']:.1f}L {int(r['engine_hp'])}HP", axis=1)
    return list(labels.value_counts().index[:MAX_ENGINES])


def _catalog_names() -> dict:
    """(make, line, tier) → variant names from the catalog, most engines first."""
    e = pd.read_csv(REF_DIR / "catalog" / "engines.csv", usecols=["make", "model_line", "variant", "variant_tier"])
    counts = e.groupby(["make", "model_line", "variant_tier", "variant"]).size().reset_index(name="n")
    names = {}
    for (mk, line, tier), g in counts.sort_values("n", ascending=False).groupby(["make", "model_line", "variant_tier"]):
        vals = [v for v in g["variant"] if not (tier > 0 and v.lower() == line.lower())]
        names[(mk.lower(), line.lower(), int(tier))] = vals[:MAX_NAMES_PER_TIER]
    return names


def _catalog_years() -> dict:
    """(make, line, tier) → years the catalog says that variant tier was built (1990+)."""
    e = pd.read_csv(REF_DIR / "catalog" / "engines.csv", usecols=["make", "model_line", "variant_tier", "phase_start"])
    ph = pd.read_csv(REF_DIR / "catalog" / "phases.csv", usecols=["make", "model_line", "phase_start", "phase_end"])
    e = e.drop_duplicates().merge(ph, on=["make", "model_line", "phase_start"], how="left")
    years = {}
    for r in e.itertuples():
        end = 2026 if pd.isna(r.phase_end) else int(r.phase_end)
        span = range(max(int(r.phase_start), 1990), min(end, 2026) + 1)
        years.setdefault((r.make.lower(), r.model_line.lower(), int(r.variant_tier)), set()).update(span)
    return years


def main() -> None:
    print("[EU-LOOKUP] Loading AutoScout24 data + taxonomy (takes a minute) ...")
    df = load_eu_enriched()
    df = df[df["model_line"].notna() & (df["model_line"] != "unknown")]
    print(f"[EU-LOOKUP] {len(df):,} rows")
    names = _catalog_names()
    cat_years = _catalog_years()

    lookup: dict = {}
    family_map: dict = {}
    n_lines = n_variants = 0
    for (make, line), g in df.groupby(["manufacturer", "model_line"]):
        if len(g) < MIN_ROWS_PER_LINE:
            continue
        variants, used_names = [], set()
        for tier, v in g.sort_values("variant_tier").groupby("variant_tier"):
            tier = int(tier)
            family_map[f"{make}|{line}|{tier}"] = v["model_family"].mode().iat[0]
            if len(v) < MIN_ROWS_PER_VARIANT:
                continue
            labels = [n for n in names.get((make.lower(), line.lower(), tier), []) if n not in used_names]
            labels = labels or ([line] if tier == 0 else [f"{line} ({VARIANT_NAMES[tier]})"])
            used_names.update(labels)              # "M3" shows once, at its lowest tier
            data_years = set(v["year"].dropna().astype(int).tolist())
            # offer every year the car was built (catalog), not only years we have listings for;
            # data_years keeps what the model has actually seen (for coverage warnings later)
            all_years = data_years | cat_years.get((make.lower(), line.lower(), tier), set())
            spec = {
                "tier": tier,
                "level": VARIANT_NAMES[tier],
                "listings": int(len(v)),
                "years": sorted(all_years, reverse=True),
                "data_years": sorted(data_years, reverse=True),
                "engines": _engine_options(v),
                "transmissions": _clean_values(v["transmission"]),
                "drivetrains": _clean_values(v["drivetrain"]),
            }
            # several catalog names can share one tier (M340i / M340d): same data, own label
            for name in labels:
                variants.append({"name": name, **spec})
            n_variants += 1
        if not variants:
            continue
        variants.sort(key=lambda x: (x["tier"], -x["listings"], x["name"]))
        lookup.setdefault(make, {})[line] = {
            "segment": str(g["segment"].iat[0]),
            "exterior_colors": _clean_values(g["exterior_color"], MAX_COLORS),
            "interior_colors": _clean_values(g["interior_color"], MAX_COLORS),
            "variants": variants,
        }
        n_lines += 1

    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(lookup, indent=1, ensure_ascii=False), encoding="utf-8")
    FAMILY_MAP_JSON.write_text(json.dumps(family_map, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"[EU-LOOKUP] {len(lookup)} manufacturers, {n_lines} model lines, {n_variants} variant tiers")
    print(f"[EU-LOOKUP] Saved {OUTPUT_JSON} and {FAMILY_MAP_JSON.name}")


if __name__ == "__main__":
    main()
