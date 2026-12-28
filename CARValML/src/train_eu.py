"""
Train an EU model on the AutoScout24 dataset.

Separate from the old US train.py because the EU pipeline differs structurally:
the loader (data_loading_eu) already produces every engineered column, so we
skip the FeatureEngineer step and feed the clean frame straight to the
preprocessor.

Protocol (src/evaluation.py): fit on train → report val (this is what tuning
decisions use) → refit on train+val → score test once for the record. Val and
test are each scored twice: with every form field filled, and with only
make/model/year/mileage (what the API sees when the user skips the rest).

Range models (config.quantiles set, e.g. eu_v5) also: calibrate the 80% / 50%
bands on val with the train-only model (src/ranges.py, conformal per support
bucket and form completeness), get the unseen-line / unseen-brand widening from
leave-one-line-out and leave-one-brand-out fits, then report band coverage on
test with the final train+val model. The calibration and the support table are
saved next to the model as model_<tag>.ranges.json (the API needs it).

Usage:
    python -m src.train_eu              # default: eu_v6
    python -m src.train_eu eu_v4
"""
from pathlib import Path
from datetime import datetime
import json
import sys
import time

import numpy as np
import joblib
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.compose import TransformedTargetRegressor
from xgboost import XGBRegressor

from . import ranges as R
from .config import CONFIGS
from .data_sources import latest_market_year, load_frame
from .evaluation import price_metrics, mask_to_form, field_dropout
from .preprocessing import build_preprocessor
from .taxonomy import REF_DIR

MODELS_DIR = Path("models")
DEFAULT_CONFIG = "eu_v6"
LOLO_LINES = 25
LOBO_BRANDS = ["Volvo", "Suzuki", "Honda", "Hyundai", "Maserati", "Rolls-Royce", "Ford"]


def _build_eu_model(cfg):
    """Preprocess -> XGBoost, wrapped in log-target. No FeatureEngineer."""
    params = dict(cfg.model_params)
    if cfg.quantiles:
        params.update(objective="reg:quantileerror", quantile_alpha=np.array(cfg.quantiles))
    if cfg.monotone:
        # numeric features pass through first, in config order; XGBoost treats the
        # remaining (one-hot) columns as unconstrained
        assert cfg.native_missing, "monotone constraints need the passthrough preprocessor"
        params["monotone_constraints"] = "(" + ",".join(str(cfg.monotone.get(f, 0)) for f in cfg.numeric_features) + ")"
    pipeline = Pipeline(steps=[
        ("preprocess", build_preprocessor(cfg)),
        ("regressor", XGBRegressor(**params)),
    ])
    if cfg.log_target:
        return TransformedTargetRegressor(
            regressor=pipeline,
            func=np.log1p,
            inverse_func=np.expm1,
            check_inverse=False,
        )
    return pipeline


def fit_eu_model(cfg, frame: pd.DataFrame):
    """Build + fit, applying the config's training-only field dropout."""
    if cfg.field_dropout:
        frame = field_dropout(frame, cfg.field_dropout, seed=cfg.random_state)
    feature_cols = cfg.numeric_features + cfg.categorical_features
    fit_params = {}
    if cfg.german_2025_weight:
        german = (frame["source"] == "as24") & (frame["country_code"].astype(str) == "DE")
        fit_params["regressor__sample_weight"] = np.where(german, cfg.german_2025_weight, 1.0)
    return _build_eu_model(cfg).fit(frame[feature_cols], frame["price"], **fit_params)


def predict_point(model, X) -> np.ndarray:
    """The price: the prediction itself, or the median column of a range model."""
    p = np.asarray(model.predict(X))
    if p.ndim == 1:
        return p
    return R.sort_quantiles(p)[:, p.shape[1] // 2]


def _score(model, part: pd.DataFrame, feature_cols) -> dict:
    """Metrics for one split under both form scenarios."""
    X = part[feature_cols]
    return {
        "form_all_fields": price_metrics(part["price"], predict_point(model, mask_to_form(X, True))),
        "form_minimal": price_metrics(part["price"], predict_point(model, mask_to_form(X, False))),
    }


def _print_scores(title: str, scores: dict):
    print(f"\n  {title}")
    for scenario, m in scores.items():
        print(f"    {scenario:<16} MAE EUR {m['mae']:>8,.0f}   MAPE {m['mape']:5.1f}%   "
              f"MdAPE {m['mdape']:5.1f}%   R2 {m['r2']:.3f}   within10 {m['within_10']:4.1f}%")


# ── price ranges ──────────────────────────────────────────────────────────────

def _quantiles_by_scenario(model, part, feature_cols) -> dict:
    X = part[feature_cols]
    return {"full form": R.sort_quantiles(model.predict(mask_to_form(X, True))),
            "minimal form": R.sort_quantiles(model.predict(mask_to_form(X, False)))}


def _buckets(table, part) -> np.ndarray:
    brands, lines = R.known_sets(table)
    return np.array([R.support_bucket(table, brands, lines, *r) for r in
                     zip(part["manufacturer"], part["model_line"], part["variant_tier"], part["year"])])


def _unseen_scores(cfg, df, train, feature_cols) -> dict:
    """Band scores for cars a model never saw: whole model lines / brands left out."""
    sizes = df.groupby(["manufacturer", "model_line"]).size()
    mid = sizes[(sizes >= 100) & (sizes <= 2000)].sort_values()
    lines = list(mid.index[::max(len(mid) // LOLO_LINES, 1)][:LOLO_LINES])
    out = {band: {"unseen line": [], "unseen brand": []} for band in R.BANDS}
    jobs = [("unseen line", g) for g in lines] + [("unseen brand", b) for b in LOBO_BRANDS]
    for i, (kind, g) in enumerate(jobs, 1):
        if kind == "unseen line":
            mask_all = (df["manufacturer"] == g[0]) & (df["model_line"] == g[1])
            mask_tr = (train["manufacturer"] == g[0]) & (train["model_line"] == g[1])
        else:
            mask_all, mask_tr = df["manufacturer"] == g, train["manufacturer"] == g
        # train + val rows of the held-out line only: test stays untouched until the final
        # score (until eu_v7 the test rows of these lines fed the "unseen" widening; 20 test
        # rows landed in those buckets, so the published coverage didn't move, but the
        # protocol was broken on paper)
        held = df[mask_all & (df["split"] != "test")]
        if held.empty:
            continue
        q = R.sort_quantiles(fit_eu_model(cfg, train[~mask_tr]).predict(held[feature_cols]))
        for band in R.BANDS:
            out[band][kind].append(R.band_scores(q, held["price"].to_numpy(), band))
        print(f"    [{i}/{len(jobs)}] {kind}: {g if isinstance(g, str) else ' '.join(g)} (n={len(held)})")
    return out


def _range_report(q_by_scen, y, buckets, calib, ages) -> list:
    rows = []
    for scen in R.SCENARIOS:
        Q80, Q50 = [np.array([R.widening(calib, band, scen, b, a) for b, a in zip(buckets, ages)]) for band in ("80", "50")]
        cal = R.widen(q_by_scen[scen], Q80, Q50)
        labels = np.array([R.age_label(a) for a in ages])
        for bk in ["ALL"] + R.BUCKETS + list(dict.fromkeys(R.age_label(e[0]) for e in R.AGE_EDGES)):
            m = np.ones(len(y), bool) if bk == "ALL" else labels == bk if bk.startswith("age") else buckets == bk
            row = {"scenario": scen, "bucket": bk}
            for band in R.BANDS:
                st = R.band_coverage(cal[m], y[m], band)
                row.update({"n": st["n"], f"cov{band}": st["coverage"], f"width{band}": st["median_width_pct"]})
            rows.append(row)
    return rows


def train_eu(config_name: str = DEFAULT_CONFIG):
    cfg = CONFIGS[config_name]
    version_tag = cfg.version_tag or datetime.now().strftime("eu_%Y%m%d_%H%M%S")
    t0 = time.time()

    sources = cfg.sources or ("as24",)
    # the generation table as it is NOW: read before the long fit, so the copy pinned next
    # to the model is the one the frame was built with even if the CSV is edited meanwhile
    generations_snapshot = (REF_DIR / "generations.csv").read_bytes()
    print(f"[{version_tag}] Loading {' + '.join(sources)} ... (device: {cfg.model_params.get('device', 'cpu')})")
    df = load_frame(cfg)
    prep = df.attrs.get("prep", {})
    if prep.get("dropped"):
        print(f"[{version_tag}] Data preparation: {json.dumps(prep, default=str)}")

    feature_cols = cfg.numeric_features + cfg.categorical_features
    missing = [c for c in feature_cols if c not in df.columns]
    if missing:
        raise ValueError(f"Config references columns not in the EU frame: {missing}")

    train = df[df["split"] == "train"]
    val = df[df["split"] == "val"]
    test = df[df["split"] == "test"]
    print(f"[{version_tag}] {len(feature_cols)} features | "
          f"train {len(train):,}  val {len(val):,}  test {len(test):,}")
    if cfg.sources and len(cfg.sources) > 1:
        print(f"[{version_tag}] rows per source and split:\n{pd.crosstab(df['source'], df['split']).to_string()}")

    print(f"[{version_tag}] Fitting on train ...")
    model = fit_eu_model(cfg, train)
    val_scores = _score(model, val, feature_cols)

    calib, range_rows = None, None
    if cfg.quantiles:
        print(f"[{version_tag}] Calibrating price ranges on val ...")
        table_train = R.support_table(train)
        val_q = _quantiles_by_scenario(model, val, feature_cols)
        val_b = _buckets(table_train, val)
        print(f"[{version_tag}] Unseen-car widening (leave-one-line-out / leave-one-brand-out) ...")
        unseen = _unseen_scores(cfg, df, train, feature_cols)
        calib = R.calibrate(val_q, val["price"].to_numpy(), {s: val_b for s in R.SCENARIOS}, unseen)
        if cfg.range_by_age:
            calib = R.calibrate_ages(calib, val_q, val["price"].to_numpy(), val_b, val["car_age"].to_numpy())
        # the train-only predictions on val: the ranges can be recalibrated later without another training run
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        joblib.dump({"id": val["id"].to_numpy(), "price": val["price"].to_numpy(), "quantiles": val_q, "bucket": val_b,
                     "car_age": val["car_age"].to_numpy(), "unseen_scores": unseen},
                    MODELS_DIR / f"model_{version_tag}.val_quantiles.pkl")

    print(f"[{version_tag}] Refitting on train+val for the final model ...")
    train_val = pd.concat([train, val])
    model = fit_eu_model(cfg, train_val)
    test_scores = _score(model, test, feature_cols)
    # per dataset: the AutoScout24 test cars are the same rows every earlier version was scored on
    test_by_source = ({s: _score(model, part, feature_cols) for s, part in test.groupby("source")}
                      if cfg.sources and len(cfg.sources) > 1 else {})

    print(f"\n{'=' * 72}\n  {version_tag}  (as served by the API)")
    _print_scores("VAL  (fit on train; use these for decisions)", val_scores)
    _print_scores("TEST (fit on train+val; record only)", test_scores)
    for s, sc in test_by_source.items():
        _print_scores(f"TEST, {s} only ({(test['source'] == s).sum():,} cars)", sc)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    if cfg.quantiles:
        table_tv = R.support_table(train_val)
        test_q = _quantiles_by_scenario(model, test, feature_cols)
        range_rows = _range_report(test_q, test["price"].to_numpy(), _buckets(table_tv, test), calib,
                                   test["car_age"].to_numpy())
        print("\n  TEST price ranges (target: 80% band covers 80%, 50% band covers 50%)")
        print(pd.DataFrame(range_rows).round(1).to_string(index=False))
        ranges_path = MODELS_DIR / f"model_{version_tag}.ranges.json"
        ranges_path.write_text(json.dumps({
            "quantiles": cfg.quantiles, "bands": {k: v[2] for k, v in R.BANDS.items()},
            "calibration": calib, "support_table": table_tv,
            "test_coverage": range_rows, "generated": datetime.now().isoformat(timespec="seconds"),
            # the market the API prices in, and how many listings the model learned from
            "market_year": latest_market_year(cfg.sources) if cfg.sources else None,
            "n_rows": int(len(df)),
        }, indent=1), encoding="utf-8")
        print(f"[{version_tag}] Saved range calibration to {ranges_path}")
    print("=" * 72)

    model_path = MODELS_DIR / f"model_{version_tag}.pkl"
    joblib.dump(model, model_path)
    # the generation table this model learned from: the API and the form use this copy, so
    # later edits to generations.csv never reach a model that wasn't trained on them
    (MODELS_DIR / f"model_{version_tag}.generations.csv").write_bytes(generations_snapshot)
    print(f"[{version_tag}] Saved model to {model_path}")

    registry_path = MODELS_DIR / "model_registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.exists() else {}
    registry[version_tag] = {
        "version": version_tag,
        "config_name": config_name,
        "dataset": " + ".join(sources),
        "currency": "EUR",
        "n_rows": int(len(df)),
        "split": ("md5(smallest id of the car's twin ads) 70/15/15" if cfg.split_by_car else "md5(id) 70/15/15")
                 + "; final fit on train+val",
        "data_prep": prep,
        "device": cfg.model_params.get("device", "cpu"),
        "timestamp": datetime.now().isoformat(),
        "metrics": {
            # headline = test, as served with every form field filled
            "mae": test_scores["form_all_fields"]["mae"],
            "rmse": test_scores["form_all_fields"]["rmse"],
            "r2": test_scores["form_all_fields"]["r2"],
            "val": val_scores,
            "test": test_scores,
            **({"test_by_source": test_by_source} if test_by_source else {}),
            **({"ranges_test": range_rows} if range_rows else {}),
        },
        "path": str(model_path),
    }
    registry_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    print(f"[{version_tag}] Updated registry at {registry_path} ({time.time() - t0:.0f}s)")

    return version_tag, registry[version_tag]


if __name__ == "__main__":
    train_eu(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CONFIG)
