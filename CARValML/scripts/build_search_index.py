"""
Search index for the site-wide search bar: every brand, model line and version name in one small file.

Usage (from CARValML/, any Python; no packages needed):
    python scripts\\build_search_index.py
    -> carvalfrontend/public/lookup/search.json

Built from the per-brand lookup files, so build_eu_ui_lookup.py runs it as its last step. The
search bar can't use those files directly: finding "a5" would mean downloading all 81 of them (2.9 MB).
"""
import json
from pathlib import Path

LOOKUP_DIR = Path(__file__).resolve().parents[2] / "carvalfrontend" / "public" / "lookup"
OUT = LOOKUP_DIR / "search.json"
LAST_YEAR = 2025   # same as LAST_YEAR in carvalfrontend/lib/lookup.ts: the form offers nothing newer


def main():
    index = json.loads((LOOKUP_DIR / "index.json").read_text(encoding="utf-8"))["makes"]
    makes = []
    for m in index:
        lines = []
        for line in json.loads((LOOKUP_DIR / f"{m['slug']}.json").read_text(encoding="utf-8"))["lines"]:
            variants = [v for v in line["variants"] if any(y <= LAST_YEAR for y in v["years"])]
            if not variants:
                continue
            # version names worth finding on their own (RS6, M3, Golf R); placeholder names like "Golf (performance)" stay out
            names = list(dict.fromkeys(v["name"] for v in variants if v["name"] != line["line"] and "(" not in v["name"]))
            lines.append({"line": line["line"], "listings": line["listings"], "variants": names})
        makes.append({"name": m["name"], "has_data": m["has_data"], "lines": lines})
    OUT.write_text(json.dumps({"makes": makes}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    n_lines = sum(len(m["lines"]) for m in makes)
    print(f"[SEARCH] {len(makes)} brands, {n_lines} model lines -> {OUT} ({OUT.stat().st_size / 1024:,.0f} KB)")


if __name__ == "__main__":
    main()
