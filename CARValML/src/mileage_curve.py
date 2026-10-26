"""
"More km never makes a car more expensive", enforced after prediction.

Tree models learn price against mileage from the data, and where a car has few
listings that curve can wiggle: a thin 2012 RS 5 came out cheaper at 90k km than
at 200k km. XGBoost's own monotone constraints don't hold for the quantile
objective (it re-fits leaf values after each tree; reports/monotone_experiment.md),
so the fix happens here instead:

  1. price the car at every mileage of GRID plus its own exact mileage (one call)
  2. per quantile, fit the closest non-increasing curve to the log prices
     (isotonic regression), with the car's own mileage weighted OWN_WEIGHT times
  3. read any mileage off that curve by linear interpolation

Why the car's own point is in there, and weighted (reports/mileage_smoothing.md):
the model has learned real price steps at round mileages (99,000 vs 100,000 km),
so reading a car's price between 10k grid points cost ~7% MAE. With its exact
mileage included and weighted, the curve gets straightened around the car instead
of moving the car's own price, for almost no loss in accuracy.

The API uses the same smoothed curve for the single price and for the
depreciation graph, so the two always agree at the car's mileage.
"""
import numpy as np
from sklearn.isotonic import IsotonicRegression

GRID = np.arange(0, 600_001, 10_000)          # km; training data stops below 500k
OWN_WEIGHT = 10.0                              # chosen on val (src/experiment_mileage_smoothing.py)


def points(own_km: float) -> np.ndarray:
    """The mileages to price a car at: the grid plus its own mileage, sorted, unique."""
    return np.unique(np.append(GRID, float(own_km)))


def smooth(km: np.ndarray, q: np.ndarray, own_km: float, own_weight: float = OWN_WEIGHT) -> np.ndarray:
    """q: (len(km), n_quantiles) prices at the mileages `km` (from points()) → the same,
    non-increasing in mileage per quantile and still ordered across quantiles."""
    w = np.where(km == own_km, own_weight, 1.0)
    iso = IsotonicRegression(increasing=False)
    out = np.column_stack([np.exp(iso.fit_transform(km, np.log(q[:, j]), sample_weight=w))
                           for j in range(q.shape[1])])
    return np.sort(out, axis=1)


def at(km: np.ndarray, q_smooth: np.ndarray, mileages) -> np.ndarray:
    """Smoothed quantiles at any mileages (clamped to the curve's ends), shape (n, n_quantiles)."""
    m = np.atleast_1d(np.asarray(mileages, dtype=float))
    return np.column_stack([np.interp(m, km, q_smooth[:, j]) for j in range(q_smooth.shape[1])])
