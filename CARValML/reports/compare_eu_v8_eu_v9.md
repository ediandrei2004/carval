# eu_v8 vs eu_v9

_generated 2026-12-05T17:34:08 by `python -m src.compare_models eu_v8 eu_v9`; the eu_v9 test cars (50,880, its cleaning and split), each model with its own generation table and badge rules_

## full form

| cars | n | MAE eu_v8 | MAE eu_v9 | change | MdAPE eu_v8 | MdAPE eu_v9 | 80% band covers (eu_v9) |
|---|---|---|---|---|---|---|---|
| all test cars | 50,880 | EUR 3,585 | EUR 3,407 | -5.0% | 8.35% | 7.63% | 79.8% |
| dataset as24 | 15,357 | EUR 5,021 | EUR 5,025 | +0.1% | 7.33% | 7.34% | 80.3% |
| dataset de2023 | 35,523 | EUR 2,964 | EUR 2,707 | -8.7% | 8.86% | 7.76% | 79.6% |
| VW / Skoda / Seat / Opel | 11,282 | EUR 2,071 | EUR 1,887 | -8.9% | 8.83% | 7.67% | 78.3% |
| BMW / Mercedes / Audi / Porsche | 23,348 | EUR 4,790 | EUR 4,674 | -2.4% | 8.02% | 7.84% | 80.3% |
| other brands | 16,250 | EUR 2,904 | EUR 2,641 | -9.1% | 8.50% | 7.28% | 80.2% |
| changeover-year cars, all brands | 3,215 | EUR 3,495 | EUR 3,418 | -2.2% | 8.74% | 8.49% | 80.2% |
| changeover-year cars, VW / Skoda / Seat / Opel | 1,014 | EUR 1,917 | EUR 1,769 | -7.8% | 9.75% | 8.84% | 78.1% |
| age 0-2y | 12,235 | EUR 5,482 | EUR 5,046 | -7.9% | 7.44% | 6.07% | 80.6% |
| age 3-5y | 15,044 | EUR 3,415 | EUR 3,289 | -3.7% | 7.03% | 6.52% | 80.7% |
| age 6-10y | 13,351 | EUR 2,894 | EUR 2,827 | -2.3% | 8.02% | 7.73% | 79.7% |
| age 11-20y | 8,899 | EUR 2,341 | EUR 2,251 | -3.8% | 13.75% | 13.40% | 77.9% |
| age 20y+ | 1,351 | EUR 3,312 | EUR 3,208 | -3.2% | 22.19% | 21.79% | 77.4% |

## minimal form

| cars | n | MAE eu_v8 | MAE eu_v9 | change | MdAPE eu_v8 | MdAPE eu_v9 | 80% band covers (eu_v9) |
|---|---|---|---|---|---|---|---|
| all test cars | 50,880 | EUR 4,450 | EUR 4,347 | -2.3% | 10.97% | 10.58% | 80.2% |
| dataset as24 | 15,357 | EUR 6,352 | EUR 6,322 | -0.5% | 9.62% | 9.52% | 81.2% |
| dataset de2023 | 35,523 | EUR 3,627 | EUR 3,493 | -3.7% | 11.63% | 11.07% | 79.8% |
| VW / Skoda / Seat / Opel | 11,282 | EUR 2,569 | EUR 2,473 | -3.7% | 11.89% | 11.29% | 78.5% |
| BMW / Mercedes / Audi / Porsche | 23,348 | EUR 5,940 | EUR 5,863 | -1.3% | 10.58% | 10.45% | 80.7% |
| other brands | 16,250 | EUR 3,613 | EUR 3,469 | -4.0% | 10.96% | 10.28% | 80.7% |
| changeover-year cars, all brands | 3,215 | EUR 4,311 | EUR 4,293 | -0.4% | 11.62% | 11.35% | 80.1% |
| changeover-year cars, VW / Skoda / Seat / Opel | 1,014 | EUR 2,266 | EUR 2,204 | -2.7% | 12.20% | 11.91% | 79.8% |
| age 0-2y | 12,235 | EUR 6,782 | EUR 6,542 | -3.5% | 9.49% | 8.55% | 80.4% |
| age 3-5y | 15,044 | EUR 4,342 | EUR 4,279 | -1.5% | 9.66% | 9.46% | 80.7% |
| age 6-10y | 13,351 | EUR 3,688 | EUR 3,635 | -1.4% | 10.79% | 10.60% | 79.9% |
| age 11-20y | 8,899 | EUR 2,662 | EUR 2,611 | -1.9% | 16.62% | 16.46% | 79.8% |
| age 20y+ | 1,351 | EUR 3,829 | EUR 3,698 | -3.4% | 26.82% | 25.94% | 78.8% |

## Read this before quoting the de2023 rows

eu_v9's de2023 prices are index-adjusted to 2025 level (`src/price_index.py`), and eu_v9 learned that adjustment, so
the tables above score eu_v8 against prices it was never trained on: the de2023 gain (-8.7% full form) is mostly that
mismatch, not accuracy. Scored fairly, against the price each seller actually listed (eu_v9's prediction with the
index undone), the two models tie (2026-12-05):

| de2023 test cars, listed prices | MAE eu_v8 | MAE eu_v9 | change | MdAPE eu_v8 | MdAPE eu_v9 |
|---|---|---|---|---|---|
| full form | EUR 2,774 | EUR 2,758 | -0.6% | 7.76% | 7.76% |
| minimal form | EUR 3,568 | EUR 3,562 | -0.2% | 11.05% | 11.07% |

The as24 rows are untouched by the index and are a fair comparison as printed (+0.1% / -0.5%: a tie). So eu_v9 is
as accurate as eu_v8; what it changes is that every training price is now a 2025 price, and about 720 implausibly
cheap listings are gone. The 80% band covers 79.8% of test cars.
