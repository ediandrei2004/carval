"""
Build the frontend dropdown lookup from the EU (AutoScout24) dataset.

Output shape matches what carvalfrontend/components/CarForm.tsx expects:
  { manufacturer: { model_family: { years, engines, transmissions,
                                    drivetrains, exterior_colors, interior_colors } } }

Engine options are synthesized as "2.0L 190HP" strings from the structured
engine_liters / engine_hp columns; the API parses them back with regexes.

Usage (from CARValML/):
    .venv\\Scripts\\python.exe scripts\\build_eu_ui_lookup.py
"""
import sys
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd

from src.data_loading_eu import load_eu_data

OUTPUT_JSON = ROOT / "data" / "processed" / "eu_valuation_lookup_ui.json"

MIN_ROWS_PER_FAMILY = 25
MAX_ENGINES = 12
MAX_COLORS = 14


def _clean_values(series: pd.Series, max_items: int | None = None) -> list[str]:
    """Unique non-empty strings, most frequent first."""
    s = series.dropna().astype(str).str.strip()
    s = s[(s.str.len() > 0) & (~s.str.lower().isin({"nan", "none", "null", "other", "unknown"}))]
    counts = s.value_counts()
    values = list(counts.index)
    if max_items:
        values = values[:max_items]
    return values


def _engine_options(group: pd.DataFrame) -> list[str]:
    """'2.0L 190HP' strings from structured columns, most common first."""
    sub = group[["engine_liters", "engine_hp"]].dropna()
    if sub.empty:
        return []
    sub = sub[(sub["engine_hp"] >= 30) & (sub["engine_hp"] <= 1500)]
    sub = sub[(sub["engine_liters"] >= 0.6) & (sub["engine_liters"] <= 9.0)]
    labels = sub.apply(
        lambda r: f"{r['engine_liters']:.1f}L {int(r['engine_hp'])}HP", axis=1
    )
    counts = labels.value_counts()
    return list(counts.index[:MAX_ENGINES])


def main() -> None:
    print("[EU-LOOKUP] Loading AutoScout24 data (takes a minute) ...")
    df = load_eu_data()
    print(f"[EU-LOOKUP] {len(df):,} rows")

    df = df[df["model_family"].notna() & (df["model_family"] != "Unknown")]

    lookup: dict = {}
    n_families = 0

    for (manufacturer, family), group in df.groupby(["manufacturer", "model_family"]):
        if len(group) < MIN_ROWS_PER_FAMILY:
            continue

        entry = {
            "years": sorted(group["year"].dropna().astype(int).unique().tolist(), reverse=True),
            "engines": _engine_options(group),
            "transmissions": _clean_values(group["transmission"]),
            "drivetrains": _clean_values(group["drivetrain"]),
            "exterior_colors": _clean_values(group["exterior_color"], MAX_COLORS),
            "interior_colors": _clean_values(group["interior_color"], MAX_COLORS),
        }
        lookup.setdefault(manufacturer, {})[family] = entry
        n_families += 1

    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(lookup, indent=1), encoding="utf-8")

    print(f"[EU-LOOKUP] {len(lookup)} manufacturers, {n_families} model families")
    print(f"[EU-LOOKUP] Saved {OUTPUT_JSON}")

    # value inventories, to align frontend option lists with the training data
    print("\n-- fuel_type values --")
    print(df["fuel_type"].value_counts().head(12).to_string())
    print("\n-- transmission values --")
    print(df["transmission"].value_counts().head(8).to_string())
    print("\n-- drivetrain values --")
    print(df["drivetrain"].value_counts().head(8).to_string())


if __name__ == "__main__":
    main()
