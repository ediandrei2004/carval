"""
Train the EU model on the AutoScout24 dataset.

Separate from src/train.py because the EU pipeline differs structurally:
the loader (data_loading_eu) already produces every engineered column, so we
skip the FeatureEngineer step (which exists only to parse the US data's
engine/mpg free-text) and feed the clean frame straight to the preprocessor.

Usage:
    python -m src.train_eu
"""
from pathlib import Path
from datetime import datetime
import json

import numpy as np
import joblib
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.compose import TransformedTargetRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor

from .config import EU_CONFIG
from .data_loading_eu import load_eu_data
from .preprocessing import build_preprocessor

MODELS_DIR = Path("models")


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


def train_eu():
    cfg = EU_CONFIG

    print("[EU] Loading AutoScout24 data ...")
    df = load_eu_data()
    print(f"[EU] Clean frame: {len(df):,} rows")

    feature_cols = cfg.numeric_features + cfg.categorical_features
    missing = [c for c in feature_cols if c not in df.columns]
    if missing:
        raise ValueError(f"Config references columns not in the EU frame: {missing}")

    X = df[feature_cols]
    y = df[cfg.target]

    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=cfg.test_size, random_state=cfg.random_state
    )
    print(f"[EU] Train: {len(X_train):,}  Val: {len(X_val):,}")

    model = _build_eu_model(cfg)
    print("[EU] Training XGBoost ...")
    model.fit(X_train, y_train)

    y_pred = model.predict(X_val)
    mae  = mean_absolute_error(y_val, y_pred)
    rmse = mean_squared_error(y_val, y_pred) ** 0.5
    r2   = r2_score(y_val, y_pred)

    print(f"\n{'='*46}")
    print(f"  EU model ({cfg.version_tag}) - validation")
    print(f"{'='*46}")
    print(f"  MAE:  EUR {mae:,.2f}")
    print(f"  RMSE: EUR {rmse:,.2f}")
    print(f"  R2:   {r2:.4f}")
    print(f"{'='*46}")

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    version_tag = cfg.version_tag or datetime.now().strftime("eu_%Y%m%d_%H%M%S")
    model_path = MODELS_DIR / f"model_{version_tag}.pkl"
    joblib.dump(model, model_path)
    print(f"[EU] Saved model to {model_path}")

    registry_path = MODELS_DIR / "model_registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.exists() else {}
    registry[version_tag] = {
        "version": version_tag,
        "config_name": "eu_v1",
        "dataset": "autoscout24",
        "currency": "EUR",
        "n_rows": int(len(df)),
        "timestamp": datetime.now().isoformat(),
        "metrics": {"mae": mae, "rmse": rmse, "r2": r2},
        "path": str(model_path),
    }
    registry_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    print(f"[EU] Updated registry at {registry_path}")

    return version_tag, registry[version_tag]


if __name__ == "__main__":
    train_eu()
