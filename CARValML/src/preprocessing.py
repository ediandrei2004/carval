# src/preprocessing.py

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer

from .config import TrainingConfig


def build_preprocessor(cfg: TrainingConfig) -> ColumnTransformer:
    """
    Returns a sklearn ColumnTransformer that:
      - imputes and scales numeric features
      - imputes and one-hot encodes categorical features
    """

    if cfg.native_missing:
        # Tree models: numeric passes through with NaN intact (XGBoost routes
        # missing values itself; scaling is irrelevant for trees), categorical
        # missing → "unknown", matching the loader's token.
        categorical_pipeline = Pipeline(steps=[
            ("imputer", SimpleImputer(strategy="constant", fill_value="unknown")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ])
        return ColumnTransformer(transformers=[
            ("num", "passthrough", cfg.numeric_features),
            ("cat", categorical_pipeline, cfg.categorical_features),
        ])

    # Numeric pipeline: fill missing with median, then scale
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )

    # Categorical pipeline: fill missing with most frequent, then one-hot
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", numeric_pipeline, cfg.numeric_features),
            ("cat", categorical_pipeline, cfg.categorical_features),
        ]
    )

    return preprocessor
