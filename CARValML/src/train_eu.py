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

Usage:
    python -m src.train_eu              # default: eu_v4
    python -m src.train_eu eu_v1
"""
from pathlib import Path
from datetime import datetime
import json
import sys

import numpy as np
import joblib
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.compose import TransformedTargetRegressor
from xgboost import XGBRegressor

from .config import CONFIGS
from .data_loading_eu import load_eu_enriched
from .evaluation import assign_split, price_metrics, mask_to_form, field_dropout
from .preprocessing import build_preprocessor

MODELS_DIR = Path("models")
DEFAULT_CONFIG = "eu_v4"


def _build_eu_model(cfg):
    """Preprocess -> XGBoost, wrapped in log-target. No FeatureEngineer."""
    pipeline = Pipeline(steps=[
        ("preprocess", build_preprocessor(cfg)),
        ("regressor", XGBRegressor(**cfg.model_params)),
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
    return _build_eu_model(cfg).fit(frame[feature_cols], frame["price"])


def _score(model, part: pd.DataFrame, feature_cols) -> dict:
    """Metrics for one split under both form scenarios."""
    X = part[feature_cols]
    return {
        "form_all_fields": price_metrics(part["price"], model.predict(mask_to_form(X, True))),
        "form_minimal": price_metrics(part["price"], model.predict(mask_to_form(X, False))),
    }


def _print_scores(title: str, scores: dict):
    print(f"\n  {title}")
    for scenario, m in scores.items():
        print(f"    {scenario:<16} MAE EUR {m['mae']:>8,.0f}   MAPE {m['mape']:5.1f}%   "
              f"MdAPE {m['mdape']:5.1f}%   R2 {m['r2']:.3f}   within10 {m['within_10']:4.1f}%")


def train_eu(config_name: str = DEFAULT_CONFIG):
    cfg = CONFIGS[config_name]
    version_tag = cfg.version_tag or datetime.now().strftime("eu_%Y%m%d_%H%M%S")

    print(f"[{version_tag}] Loading AutoScout24 data ...")
    df = load_eu_enriched()
    df["split"] = assign_split(df["id"])

    feature_cols = cfg.numeric_features + cfg.categorical_features
    missing = [c for c in feature_cols if c not in df.columns]
    if missing:
        raise ValueError(f"Config references columns not in the EU frame: {missing}")

    train = df[df["split"] == "train"]
    val = df[df["split"] == "val"]
    test = df[df["split"] == "test"]
    print(f"[{version_tag}] {len(feature_cols)} features | "
          f"train {len(train):,}  val {len(val):,}  test {len(test):,}")

    print(f"[{version_tag}] Fitting on train ...")
    model = fit_eu_model(cfg, train)
    val_scores = _score(model, val, feature_cols)

    print(f"[{version_tag}] Refitting on train+val for the final model ...")
    train_val = pd.concat([train, val])
    model = fit_eu_model(cfg, train_val)
    test_scores = _score(model, test, feature_cols)

    print(f"\n{'=' * 72}\n  {version_tag}  (as served by the API)")
    _print_scores("VAL  (fit on train; use these for decisions)", val_scores)
    _print_scores("TEST (fit on train+val; record only)", test_scores)
    print("=" * 72)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    model_path = MODELS_DIR / f"model_{version_tag}.pkl"
    joblib.dump(model, model_path)
    print(f"[{version_tag}] Saved model to {model_path}")

    registry_path = MODELS_DIR / "model_registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.exists() else {}
    registry[version_tag] = {
        "version": version_tag,
        "config_name": config_name,
        "dataset": "autoscout24",
        "currency": "EUR",
        "n_rows": int(len(df)),
        "split": "md5(id) 70/15/15; final fit on train+val",
        "timestamp": datetime.now().isoformat(),
        "metrics": {
            # headline = test, as served with every form field filled
            "mae": test_scores["form_all_fields"]["mae"],
            "rmse": test_scores["form_all_fields"]["rmse"],
            "r2": test_scores["form_all_fields"]["r2"],
            "val": val_scores,
            "test": test_scores,
        },
        "path": str(model_path),
    }
    registry_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    print(f"[{version_tag}] Updated registry at {registry_path}")

    return version_tag, registry[version_tag]


if __name__ == "__main__":
    train_eu(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CONFIG)
