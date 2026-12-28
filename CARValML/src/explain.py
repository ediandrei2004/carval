"""
SHAP explanations: what pushed one car's price up or down.

XGBoost computes exact TreeSHAP contributions itself (`pred_contribs=True`): for
every prediction, bias + the sum of all column contributions = the model's
log-price exactly. For eu_v5 (a quantile model) we explain the median (q50),
which is the price shown in the app.

The 944 model columns (one-hot categories etc.) are summed back into the
factors a person understands (GROUPS), e.g. every model_line_* column → "Model".
Effects are reported two ways:
  pct   exp(c) − 1: the factor's multiplicative effect on its own
  eur   the factor's share of (price − baseline), split in proportion to the
        log contributions, so the euro amounts add up exactly to the price
The baseline is exp(bias) − 1, the model's price for the average listing.

Usage (global report for the thesis):
    python -m src.explain   -> reports/shap_global.{md,json} + reports/figures/shap_global.png
"""
from pathlib import Path
import json

import numpy as np
import pandas as pd
import xgboost as xgb

GROUPS = {
    "Model": ["manufacturer", "model_family", "model_line", "brand_tier", "segment",
              "length_mm", "width_mm", "height_mm", "curb_weight_kg"],      # eu_v10+: the car's size
    "Version": ["variant_tier"],
    "Shape": ["shape"],                  # eu_v10+: saloon, estate, coupe ...
    "Generation": ["gen_code", "gen_index", "gen_start", "design_age", "facelift"],
    "Age": ["year", "car_age"],
    "Mileage": ["mileage", "km_per_year"],
    "Engine": ["engine_hp", "engine_liters", "hp_per_ton"],
    "Gearbox": ["transmission"],
    "Drivetrain": ["drivetrain"],
    "Fuel": ["fuel_type"],
    "Colours": ["exterior_color", "interior_color"],
    "Market": ["listing_year"],          # eu_v6+: which year's market the price is from
}
_FEATURE_TO_GROUP = {f: g for g, fs in GROUPS.items() for f in fs}


class Explainer:
    """Wraps a fitted eu_* model (TransformedTargetRegressor → Pipeline) for TreeSHAP."""

    def __init__(self, model, cfg):
        pipe = model.regressor_ if hasattr(model, "regressor_") else model
        self.pre = pipe.named_steps["preprocess"]
        self.booster = pipe.named_steps["regressor"].get_booster()
        self.features = cfg.numeric_features + cfg.categorical_features
        self.median_idx = len(cfg.quantiles) // 2 if cfg.quantiles else None
        cats = sorted(cfg.categorical_features, key=len, reverse=True)
        cols = self.pre.get_feature_names_out()
        group_of_col = []
        for c in cols:
            src = c.split("__", 1)[1]
            feat = src if src in self.features else next(
                (f for f in cats if src.startswith(f + "_")), src)
            group_of_col.append(_FEATURE_TO_GROUP.get(feat, "Other"))
        self.groups = [g for g in list(GROUPS) + ["Other"] if g in set(group_of_col)]
        # column → group summing matrix (n_cols+1 incl. bias) × n_groups
        m = np.zeros((len(cols), len(self.groups)))
        for i, g in enumerate(group_of_col):
            m[i, self.groups.index(g)] = 1.0
        self.col_to_group = m

    def contributions(self, X: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        """(bias per row, grouped log contributions n × groups) for the price output."""
        dm = xgb.DMatrix(self.pre.transform(X[self.features]))
        c = self.booster.predict(dm, pred_contribs=True)
        if c.ndim == 3:                                   # multi-quantile: (n, quantiles, cols+1)
            c = c[:, self.median_idx, :]
        return c[:, -1], c[:, :-1] @ self.col_to_group

    def explain_row(self, X: pd.DataFrame) -> dict:
        """Drivers for one car, largest absolute effect first."""
        bias, g = self.contributions(X.iloc[[0]])
        bias, g = float(bias[0]), g[0]
        baseline = float(np.expm1(bias))
        price = float(np.expm1(bias + g.sum()))
        total = g.sum()
        if abs(total) > 1e-3:
            eur = (price - baseline) * g / total
        else:                                             # nothing net: fall back to multiplicative
            eur = baseline * np.expm1(g)
        drivers = [{"factor": name, "log": float(v), "pct": float(np.expm1(v) * 100), "eur": float(e)}
                   for name, v, e in zip(self.groups, g, eur)]
        drivers.sort(key=lambda d: -abs(d["eur"]))
        return {"baseline": baseline, "price": price, "drivers": drivers}


def global_report(n_rows: int | None = None):
    """Mean |SHAP| per factor on the test split (full form), for the thesis."""
    import joblib
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from .config import CONFIGS
    from .data_loading_eu import load_eu_enriched
    from .evaluation import assign_split, mask_to_form

    cfg = CONFIGS["eu_v5"]
    model = joblib.load(Path("models") / f"model_{cfg.version_tag}.pkl")
    pipe = model.regressor_
    pipe.named_steps["regressor"].set_params(device="cpu")
    pipe.named_steps["regressor"].get_booster().set_param({"device": "cpu"})
    ex = Explainer(model, cfg)

    df = load_eu_enriched()
    df["split"] = assign_split(df["id"])
    test = df[df["split"] == "test"]
    if n_rows:
        test = test.head(n_rows)
    out = {}
    for scen, keep in [("full form", True), ("minimal form", False)]:
        bias, g = ex.contributions(mask_to_form(test[ex.features], keep))
        imp = np.abs(g).mean(axis=0)
        share = imp / imp.sum() * 100
        out[scen] = pd.DataFrame({"factor": ex.groups, "mean_abs_log": imp,
                                  "mean_abs_pct": np.expm1(imp) * 100, "share_pct": share}
                                 ).sort_values("mean_abs_log", ascending=False)
    # sanity: contributions reproduce the model's median exactly
    Xs = test[ex.features]
    b, g = ex.contributions(Xs)
    raw = ex.booster.predict(xgb.DMatrix(ex.pre.transform(Xs)), output_margin=True)
    raw = raw[:, ex.median_idx] if raw.ndim == 2 else raw
    max_err = float(np.abs(b + g.sum(axis=1) - raw).max())

    reports = Path("reports")
    (reports / "figures").mkdir(parents=True, exist_ok=True)
    full = out["full form"].iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.barh(full["factor"], full["mean_abs_pct"], color="#2a78d6", height=0.6)
    ax.set_xlabel("Average effect on the price (± %, mean |SHAP|)")
    ax.set_title("What drives used-car prices in the model (eu_v5, test set)", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    for y, v in enumerate(full["mean_abs_pct"]):
        ax.text(v + 0.3, y, f"{v:.1f}%", va="center", fontsize=8)
    fig.tight_layout()
    fig.savefig(reports / "figures" / "shap_global.png", dpi=160)

    def table(t):
        lines = ["| factor | mean effect | share of total |", "|---|---|---|"]
        lines += [f"| {r.factor} | ±{r.mean_abs_pct:.1f}% | {r.share_pct:.1f}% |" for r in t.itertuples()]
        return "\n".join(lines)

    md = ["# Global SHAP importance (eu_v5, test set)", "",
          f"{len(test):,} test listings. TreeSHAP on the median (q50) in log space, columns summed per factor.",
          f"Sanity check: bias + contributions reproduce the model output to within {max_err:.1e} (log).", "",
          "## Full form", "", table(out["full form"]), "",
          "## Minimal form (make, model, version, year, km only)", "", table(out["minimal form"]), "",
          "![global SHAP](figures/shap_global.png)", ""]
    (reports / "shap_global.md").write_text("\n".join(md), encoding="utf-8")
    (reports / "shap_global.json").write_text(json.dumps(
        {k: v.to_dict(orient="records") for k, v in out.items()} | {"max_reconstruction_error": max_err},
        indent=2), encoding="utf-8")
    print(out["full form"].round(3).to_string(index=False))
    print(f"\nmax reconstruction error: {max_err:.1e}  -> reports/shap_global.md, reports/figures/shap_global.png")
    return out


if __name__ == "__main__":
    global_report()
