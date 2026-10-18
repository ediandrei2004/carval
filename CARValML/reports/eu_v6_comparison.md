# eu_v5 vs eu_v6

_generated 2026-10-18T16:11:41 by `python -m src.compare_eu_v6`_

eu_v5: AutoScout24 2025 only (107,951 listings). eu_v6: + Germany 2023 (345,804 listings in total), age at the listing date, `listing_year`. Prices are the calibrated median; bands are the conformal 80% bands.

## AutoScout24 test cars, full form

| model | n | MAE | MdAPE | R2 | within 10% | 80% band covers | 80% band width |
|---|---|---|---|---|---|---|---|
| eu_v5 | 16,158 | EUR 5,358 | 7.6% | 0.939 | 61.3% | 80.6% | 31.1% |
| eu_v6 | 16,158 | EUR 5,148 | 7.4% | 0.944 | 62.7% | 80.6% | 30.6% |

### by brand group (full form)

| brand group | n | MAE v5 | MAE v6 | change | MdAPE v5 | MdAPE v6 |
|---|---|---|---|---|---|---|
| BMW / Mercedes / Audi / Porsche | 13,460 | EUR 5,855 | EUR 5,643 | -3.6% | 7.4% | 7.2% |
| other brands | 2,174 | EUR 2,157 | EUR 2,066 | -4.2% | 8.6% | 8.0% |
| brands with <1,000 listings before | 524 | EUR 5,872 | EUR 5,231 | -10.9% | 11.3% | 10.2% |

### by age at listing (full form)

| age at listing | n | MAE v5 | MAE v6 | change | MdAPE v5 | MdAPE v6 |
|---|---|---|---|---|---|---|
| 0-2y | 5,570 | EUR 7,561 | EUR 7,177 | -5.1% | 6.4% | 6.0% |
| 3-5y | 4,607 | EUR 4,431 | EUR 4,345 | -1.9% | 7.2% | 7.2% |
| 6-10y | 3,769 | EUR 4,039 | EUR 3,852 | -4.6% | 8.0% | 7.7% |
| 11-20y | 1,719 | EUR 3,895 | EUR 3,833 | -1.6% | 12.6% | 12.3% |
| 20y+ | 493 | EUR 4,318 | EUR 4,228 | -2.1% | 18.5% | 17.8% |

### by price band (full form)

| price band | n | MAE v5 | MAE v6 | change | MdAPE v5 | MdAPE v6 |
|---|---|---|---|---|---|---|
| 25-50k | 5,205 | EUR 3,243 | EUR 3,178 | -2.0% | 7.2% | 7.0% |
| 50-100k | 4,386 | EUR 5,925 | EUR 5,766 | -2.7% | 6.4% | 6.2% |
| 10-25k | 3,405 | EUR 2,059 | EUR 1,954 | -5.1% | 8.3% | 7.9% |
| 100k+ | 1,956 | EUR 17,990 | EUR 17,012 | -5.4% | 7.6% | 7.2% |
| <10k | 1,206 | EUR 1,252 | EUR 1,184 | -5.4% | 18.1% | 17.4% |

## AutoScout24 test cars, minimal form

| model | n | MAE | MdAPE | R2 | within 10% | 80% band covers | 80% band width |
|---|---|---|---|---|---|---|---|
| eu_v5 | 16,158 | EUR 6,680 | 9.8% | 0.912 | 51.0% | 80.9% | 40.5% |
| eu_v6 | 16,158 | EUR 6,526 | 9.6% | 0.918 | 51.8% | 81.5% | 39.8% |

## Germany 2023 test cars (eu_v6 only)

| model | n | MAE | MdAPE | R2 | within 10% | 80% band covers | 80% band width |
|---|---|---|---|---|---|---|---|
| all (full form) | 35,706 | EUR 2,892 | 7.8% | 0.927 | 59.7% | 79.9% | 32.8% |
| brands absent from AutoScout24 2025 (full form) | 10,355 | EUR 2,713 | 6.6% | 0.953 | 66.2% | 80.3% | 27.9% |

| model | n | MAE | MdAPE | R2 | within 10% | 80% band covers | 80% band width |
|---|---|---|---|---|---|---|---|
| all (minimal form) | 35,706 | EUR 3,705 | 11.2% | 0.909 | 45.5% | 79.9% | 45.2% |
| brands absent from AutoScout24 2025 (minimal form) | 10,355 | EUR 3,706 | 9.8% | 0.930 | 50.5% | 79.7% | 40.2% |

