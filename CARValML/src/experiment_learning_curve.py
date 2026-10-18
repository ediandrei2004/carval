"""
Learning curve: would more data help, and where?

    python -m src.experiment_learning_curve   (~16 min on GPU; --report-only redraws from the saved json)
        -> reports/learning_curve.{md,json} + reports/figures/learning_curve.png

The eu_v6 model (same settings) is trained on nested random subsets of the
training split (10/25/50/75/100%) and scored on the full validation split, by
how many comparable listings each car has in the full training data
(same make + model line + version tier within ±2 model years, as in
src/ranges.py). A curve still falling at 100% means more data pays off; a flat
one means the remaining error is noise the data can't explain (condition,
equipment, seller). A power law  error(n) = a + b * n^-c  fitted per group gives
a rough extrapolation to bigger datasets; `a` estimates the floor.

All fits run on one device (the GPU): CPU and GPU results differ slightly, which
would blur the comparison between training sizes.
"""
import json
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

from . import ranges as R
from .config import CONFIGS
from .data_sources import load_training_frame
from .evaluation import assign_split, mask_to_form, price_metrics
from .train_eu import fit_eu_model, predict_point

REPORTS = Path(__file__).resolve().parents[1] / "reports"
FRACTIONS = [0.10, 0.25, 0.50, 0.75, 1.00]
GROUPS = ["200+", "50-199", "10-49", "under 10"]
# reference palette, categorical slots 1-4 in fixed order (dataviz skill)
COLORS = {"200+": "#2a78d6", "50-199": "#eb6834", "10-49": "#1baf7a", "under 10": "#eda100"}
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"


def _group(n: int) -> str:
    return "200+" if n >= 200 else "50-199" if n >= 50 else "10-49" if n >= 10 else "under 10"


def _power(n, a, b, c):
    return a + b * np.power(n, -c)


def main():
    cfg = CONFIGS["eu_v6"]
    cols = cfg.numeric_features + cfg.categorical_features
    df = load_training_frame(cfg.sources)
    df["split"] = assign_split(df["id"])
    train = df[df["split"] == "train"].sample(frac=1.0, random_state=42)   # shuffled once: nested subsets
    val = df[df["split"] == "val"].copy()

    table = R.support_table(train)
    val["support"] = [R.support_count(table, *r) for r in
                      zip(val["manufacturer"], val["model_line"], val["variant_tier"], val["year"])]
    val["group"] = val["support"].map(_group)

    rows = []
    for frac in FRACTIONS:
        part = train.iloc[: int(len(train) * frac)]
        t = time.time()
        model = fit_eu_model(cfg, part)
        secs = time.time() - t
        for scen, keep in [("full form", True), ("minimal form", False)]:
            pred = predict_point(model, mask_to_form(val[cols], keep))
            slices = [("all cars", np.ones(len(val), bool))]
            slices += [(f"source {s}", (val["source"] == s).to_numpy()) for s in sorted(val["source"].unique())]
            slices += [(g, (val["group"] == g).to_numpy()) for g in GROUPS]
            for name, m in slices:
                met = price_metrics(val["price"].to_numpy()[m], pred[m])
                rows.append({"fraction": frac, "train_rows": len(part), "form": scen, "slice": name,
                             "n": met["n"], "mae": met["mae"], "mdape": met["mdape"],
                             "within_10": met["within_10"], "fit_s": secs})
        allc = [r for r in rows if r["fraction"] == frac and r["form"] == "full form" and r["slice"] == "all cars"][0]
        print(f"{frac:>4.0%}  {len(part):>7,} rows  {secs:>4.0f}s  MAE {allc['mae']:,.0f}  MdAPE {allc['mdape']:.2f}%",
              flush=True)

    write_outputs(rows)


def write_outputs(rows):
    """Fits, figure and report from the measured rows (re-run with --report-only)."""
    res = pd.DataFrame(rows)
    full = res[res["form"] == "full form"]

    # power-law fit per slice (MdAPE), extrapolated to 1M listings (= 700k in the 70% train split)
    fits = {}
    for name in ["all cars"] + GROUPS:
        s = full[full["slice"] == name].sort_values("train_rows")
        x, y = s["train_rows"].to_numpy(float), s["mdape"].to_numpy()
        try:
            p, _ = curve_fit(_power, x, y, p0=[y.min() * 0.8, y.max() * 10, 0.3], maxfev=20000,
                             bounds=([0, 0, 0.01], [y.min(), np.inf, 2.0]))
            fits[name] = {"floor": float(p[0]) if p[0] > 1e-3 else None, "b": float(p[1]), "c": float(p[2]),
                          "now": float(y[-1]), "at_2x": float(_power(2 * x[-1], *p)),
                          "at_1M_listings": float(_power(700_000, *p))}
        except RuntimeError:
            fits[name] = None

    # ── figure: MdAPE vs training listings, one line per support group ──
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    for g in GROUPS:
        s = full[full["slice"] == g].sort_values("train_rows")
        n = int(s["n"].iloc[0])
        ax.plot(s["train_rows"], s["mdape"], color=COLORS[g], lw=2, marker="o", ms=5, label=f"{g} comparables (n={n:,})")
    s = full[full["slice"] == "all cars"].sort_values("train_rows")
    ax.plot(s["train_rows"], s["mdape"], color=INK, lw=2, ls="--", marker="o", ms=5, label="all cars")
    # end labels, nudged apart when lines finish close together
    ends = sorted([(full[(full["slice"] == g)].sort_values("train_rows")["mdape"].iloc[-1], g, INK2) for g in GROUPS]
                  + [(s["mdape"].iloc[-1], "all cars", INK)])
    gap = (ax.get_ylim()[1] - ax.get_ylim()[0]) * 0.045
    placed = []
    for y, label, color in ends:
        ypos = max(y, placed[-1] + gap) if placed else y
        placed.append(ypos)
        ax.annotate(label, (full["train_rows"].max(), y), xytext=(full["train_rows"].max() * 1.04, ypos),
                    textcoords="data", va="center", fontsize=9, color=color)
    ax.set_xscale("log")
    ax.set_xticks(sorted(full["train_rows"].unique()))
    ax.set_xticklabels([f"{v/1000:.0f}k" for v in sorted(full["train_rows"].unique())])
    ax.minorticks_off()
    ax.set_xlabel("training listings (log scale)", color=INK2)
    ax.set_ylabel("median % error on validation cars", color=INK2)
    ax.set_title("Learning curve, eu_v6 (full form)", loc="left", color=INK, fontsize=12)
    ax.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    for side in ["left", "bottom"]:
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=INK2)
    ax.set_xlim(right=ax.get_xlim()[1] * 1.35)
    ax.legend(frameon=False, fontsize=8.5, loc="upper right")
    fig.tight_layout()
    (REPORTS / "figures").mkdir(parents=True, exist_ok=True)
    fig.savefig(REPORTS / "figures" / "learning_curve.png", dpi=160)

    # ── report ──
    stamp = datetime.now().isoformat(timespec="seconds")
    md = [f"# Learning curve: would more data help?\n\n_generated {stamp} by `python -m src.experiment_learning_curve`; "
          "eu_v6 settings, nested random subsets of the training split, scored on the full validation split (GPU)_\n",
          "![learning curve](figures/learning_curve.png)\n"]
    for scen in ["full form", "minimal form"]:
        t = res[res["form"] == scen].pivot_table(index="slice", columns="train_rows", values="mdape")
        t = t.loc[["all cars"] + [s for s in t.index if s.startswith("source")] + GROUPS]
        n = res[(res["form"] == scen) & (res["fraction"] == 1.0)].set_index("slice")["n"]
        md += [f"## Median % error (MdAPE), {scen}\n",
               "| cars | n | " + " | ".join(f"{c/1000:.0f}k" for c in t.columns) + " |",
               "|---|---|" + "---|" * len(t.columns)]
        md += [f"| {i} | {int(n[i]):,} | " + " | ".join(f"{v:.2f}%" for v in r) + " |" for i, r in zip(t.index, t.values)]
        md.append("")
    t = full.pivot_table(index="slice", columns="train_rows", values="mae").loc[["all cars"] + GROUPS]
    md += ["## MAE, full form\n", "| cars | " + " | ".join(f"{c/1000:.0f}k" for c in t.columns) + " |",
           "|---|" + "---|" * len(t.columns)]
    md += [f"| {i} | " + " | ".join(f"EUR {v:,.0f}" for v in r) + " |" for i, r in zip(t.index, t.values)]
    md += ["", "## Extrapolation (rough)\n",
           "Power law MdAPE(n) = floor + b·n^-c fitted to the five points per group. Five points and a fixed "
           "model size make this a rough guide, not a prediction; the floor is the error no amount of this kind "
           "of data removes (condition, equipment, seller pricing).\n",
           "| cars | now | with 2× the data | with 1M listings | estimated floor |", "|---|---|---|---|---|"]
    for name, f in fits.items():
        floor = f"{f['floor']:.2f}%" if f and f["floor"] is not None else "not identifiable (too noisy)"
        md.append(f"| {name} | {f['now']:.2f}% | {f['at_2x']:.2f}% | {f['at_1M_listings']:.2f}% | {floor} |"
                  if f else f"| {name} | fit failed | | | |")
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "learning_curve.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (REPORTS / "learning_curve.json").write_text(json.dumps({"generated": stamp, "rows": rows, "fits": fits},
                                                            indent=2), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    import sys
    if "--report-only" in sys.argv:
        write_outputs(json.loads((REPORTS / "learning_curve.json").read_text(encoding="utf-8"))["rows"])
    else:
        main()
