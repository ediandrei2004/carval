# eu_v5 vs eu_v6

_generated 2026-10-17T23:41:52 by `python -m src.compare_eu_v6`_

eu_v5: AutoScout24 2025 only (107,951 listings). eu_v6: + Germany 2023 (345,804 listings in total), age at the listing date, `listing_year`. Prices are the calibrated median; bands are the conformal 80% bands.

## AutoScout24 test cars, full form

| model | n | MAE | MdAPE | R2 | within 10% | 80% band covers | 80% band width |
|---|---|---|---|---|---|---|---|
| eu_v5 | 16,158 | EUR 5,358 | 7.6% | 0.939 | 61.3% | 80.6% | 31.1% |
| eu_v6 | 16,158 | EUR 5,767 | 8.1% | 0.926 | 58.6% | 81.2% | 32.7% |

### by brand group (full form)

| brand group | n | MAE v5 | MAE v6 | change | MdAPE v5 | MdAPE v6 |
|---|---|---|---|---|---|---|
| BMW / Mercedes / Audi / Porsche | 13,460 | EUR 5,855 | EUR 6,279 | 7.2% | 7.4% | 7.9% |
| other brands | 2,174 | EUR 2,157 | EUR 2,246 | 4.1% | 8.6% | 8.7% |
| brands with <1,000 listings before | 524 | EUR 5,872 | EUR 7,205 | 22.7% | 11.3% | 12.6% |

### by age at listing (full form)

| age at listing | n | MAE v5 | MAE v6 | change | MdAPE v5 | MdAPE v6 |
|---|---|---|---|---|---|---|
| 0-2y | 5,570 | EUR 7,561 | EUR 8,195 | 8.4% | 6.4% | 7.0% |
| 3-5y | 4,607 | EUR 4,431 | EUR 4,709 | 6.3% | 7.2% | 7.7% |
| 6-10y | 3,769 | EUR 4,039 | EUR 4,337 | 7.4% | 8.0% | 8.3% |
| 11-20y | 1,719 | EUR 3,895 | EUR 4,247 | 9.1% | 12.6% | 13.2% |
| 20y+ | 493 | EUR 4,318 | EUR 4,437 | 2.8% | 18.5% | 17.6% |

### by price band (full form)

| price band | n | MAE v5 | MAE v6 | change | MdAPE v5 | MdAPE v6 |
|---|---|---|---|---|---|---|
| 25-50k | 5,205 | EUR 3,243 | EUR 3,436 | 5.9% | 7.2% | 7.5% |
| 50-100k | 4,386 | EUR 5,925 | EUR 6,354 | 7.3% | 6.4% | 7.0% |
| 10-25k | 3,405 | EUR 2,059 | EUR 2,083 | 1.2% | 8.3% | 8.6% |
| 100k+ | 1,956 | EUR 17,990 | EUR 19,834 | 10.3% | 7.6% | 8.6% |
| <10k | 1,206 | EUR 1,252 | EUR 1,271 | 1.5% | 18.1% | 18.2% |

## AutoScout24 test cars, minimal form

| model | n | MAE | MdAPE | R2 | within 10% | 80% band covers | 80% band width |
|---|---|---|---|---|---|---|---|
| eu_v5 | 16,158 | EUR 6,680 | 9.8% | 0.912 | 51.0% | 80.9% | 40.5% |
| eu_v6 | 16,158 | EUR 7,075 | 10.3% | 0.899 | 49.0% | 81.1% | 41.4% |

## Germany 2023 test cars (eu_v6 only)

| model | n | MAE | MdAPE | R2 | within 10% | 80% band covers | 80% band width |
|---|---|---|---|---|---|---|---|
| all (full form) | 35,706 | EUR 3,146 | 8.6% | 0.921 | 56.0% | 80.1% | 34.6% |
| brands absent from AutoScout24 2025 (full form) | 10,355 | EUR 3,009 | 7.5% | 0.944 | 62.5% | 80.2% | 29.8% |

| model | n | MAE | MdAPE | R2 | within 10% | 80% band covers | 80% band width |
|---|---|---|---|---|---|---|---|
| all (minimal form) | 35,706 | EUR 4,218 | 12.3% | 0.863 | 42.1% | 80.0% | 48.9% |
| brands absent from AutoScout24 2025 (minimal form) | 10,355 | EUR 4,478 | 10.9% | 0.870 | 46.8% | 79.7% | 43.9% |

