# Country index: NL / AT / FR brought to German level (val, 2026-12-22)

eu_v9's settings, fit on train, scored on the val cars both frames share, at each listing's own country price level (the indexed model's NL / AT / FR predictions multiplied back by their factor). Factors: `data/processed/eu_v10_country_index.csv`; method: `src/country_index.py`.

**Reading it:** the German cars are the fair headline (the site quotes German prices, and nothing about the scoring favours either model there): MAE -0.9% full form, -0.5% minimal, bias +0.5% -> +0.2%. The NL / AT gains (-20 to -30%) are partly built in: the indexed model is handed each car's country factor at scoring time, while eu_v9 never knew the country. France is mixed (full form +1.6% MAE, minimal -3.4%). Untouched countries shift slightly down (Spain bias -1.1% -> -3.8%), because the overall level no longer carries the NL / AT / FR premium.

## full form

| cars | n | MAE eu_v9 | MAE + index | change | MdAPE eu_v9 | MdAPE + index | median bias eu_v9 | median bias + index |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| all | 50,497 | 3,457 | 3,339 | -3.4% | 7.68% | 7.53% | -0.0% | -0.0% |
| German cars (what the site quotes) | 41,339 | 3,016 | 2,989 | -0.9% | 7.58% | 7.52% | +0.5% | +0.2% |
| NL + AT + FR | 3,738 | 7,013 | 5,597 | -20.2% | 9.40% | 8.08% | -6.3% | +0.4% |
| IT + ES + BE + LU | 5,418 | 4,365 | 4,452 | +2.0% | 7.39% | 7.27% | +0.3% | -1.7% |
| country NL | 1,950 | 6,745 | 5,113 | -24.2% | 10.22% | 8.36% | -7.6% | +0.1% |
| country AT | 983 | 7,385 | 5,144 | -30.3% | 9.46% | 7.54% | -6.8% | +0.6% |
| country FR | 805 | 7,205 | 7,323 | +1.6% | 7.54% | 8.14% | -3.0% | +1.2% |
| country IT | 3,158 | 4,260 | 4,342 | +1.9% | 7.00% | 6.93% | -0.0% | -1.5% |
| country ES | 863 | 5,232 | 5,619 | +7.4% | 8.86% | 8.90% | -1.1% | -3.8% |
| country BE | 1,320 | 3,964 | 3,840 | -3.1% | 7.20% | 6.83% | +1.8% | -1.2% |

## minimal form

| cars | n | MAE eu_v9 | MAE + index | change | MdAPE eu_v9 | MdAPE + index | median bias eu_v9 | median bias + index |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| all | 50,497 | 4,415 | 4,277 | -3.1% | 10.55% | 10.35% | -0.1% | -0.1% |
| German cars (what the site quotes) | 41,339 | 3,913 | 3,892 | -0.5% | 10.64% | 10.62% | +0.4% | +0.1% |
| NL + AT + FR | 3,738 | 8,227 | 6,599 | -19.8% | 11.65% | 9.79% | -7.7% | +0.0% |
| IT + ES + BE + LU | 5,418 | 5,610 | 5,608 | -0.0% | 9.14% | 8.99% | +1.5% | -1.0% |
| country NL | 1,950 | 8,174 | 6,058 | -25.9% | 13.20% | 10.08% | -10.4% | -1.3% |
| country AT | 983 | 7,791 | 6,046 | -22.4% | 10.77% | 9.31% | -6.5% | +1.2% |
| country FR | 805 | 8,887 | 8,583 | -3.4% | 9.34% | 9.46% | -2.9% | +1.6% |
| country IT | 3,158 | 5,322 | 5,306 | -0.3% | 8.65% | 8.51% | +0.9% | -1.4% |
| country ES | 863 | 6,543 | 6,898 | +5.4% | 10.22% | 10.61% | -1.6% | -3.8% |
| country BE | 1,320 | 5,584 | 5,340 | -4.4% | 9.75% | 9.05% | +4.3% | +1.4% |

Run time 11 min. Script: `src/experiment_country.py`.
