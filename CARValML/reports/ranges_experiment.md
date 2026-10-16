# Price ranges experiment (2026-10-16T14:57:59)

Multi-quantile XGBoost (q10/q50/q90) on eu_v4's features, fit on train; conformal calibration
(CQR, Romano et al. 2019) per support bucket and form completeness on **val**; coverage on **test**.
Target: 80% of real prices inside the range.

## Median (q50) vs eu_v4 point prediction (val)

| model | scenario | mae | mdape | within_10 | within_20 |
|---|---|---|---|---|---|
| eu_v4 (point) | full form | 5,585.4 | 8.3 | 58.6 | 86.6 |
| quantile q50 | full form | 5,567.1 | 7.9 | 60.3 | 86.9 |
| eu_v4 (point) | minimal form | 6,850.5 | 10.1 | 49.4 | 79.1 |
| quantile q50 | minimal form | 6,859.7 | 9.9 | 50.5 | 79.4 |

## Coverage on test, raw vs calibrated

Support = training listings of the same make, line and variant tier within ±2 model years.
Unseen line / brand widenings come from leave-one-line-out and leave-one-brand-out runs.

| scenario | bucket | Q (log) | raw n | raw coverage | raw median_width_pct | calibrated coverage | calibrated median_width_pct |
|---|---|---|---|---|---|---|---|
| full form | ALL |  | 16158 | 76.6 | 29.3 | 80.0 | 31.3 |
| full form | unseen brand | 0.166 | 0 |  |  |  |  |
| full form | unseen line | 0.166 | 16 | 56.2 | 47.2 | 81.2 | 83.6 |
| full form | 0 | 0.166 | 25 | 60.0 | 58.1 | 80.0 | 96.2 |
| full form | 1-9 | 0.086 | 278 | 65.1 | 43.8 | 83.1 | 61.4 |
| full form | 10-49 | 0.034 | 1217 | 73.8 | 38.5 | 80.7 | 45.7 |
| full form | 50-199 | 0.015 | 3478 | 75.7 | 31.9 | 80.0 | 35.1 |
| full form | 200+ | 0.006 | 11144 | 77.6 | 28.2 | 79.8 | 29.5 |
| minimal form | ALL |  | 16158 | 78.7 | 39.3 | 80.8 | 40.8 |
| minimal form | unseen brand | 0.166 | 0 |  |  |  |  |
| minimal form | unseen line | 0.166 | 16 | 50.0 | 78.8 | 75.0 | 116.2 |
| minimal form | 0 | 0.166 | 25 | 64.0 | 87.0 | 80.0 | 124.2 |
| minimal form | 1-9 | 0.086 | 278 | 65.5 | 62.3 | 80.6 | 79.3 |
| minimal form | 10-49 | 0.023 | 1217 | 77.2 | 50.8 | 81.4 | 55.6 |
| minimal form | 50-199 | 0.006 | 3478 | 79.2 | 40.7 | 80.4 | 42.0 |
| minimal form | 200+ | 0.006 | 11144 | 79.2 | 38.0 | 80.8 | 39.3 |
