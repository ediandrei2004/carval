# eu_v7 vs eu_v8

_generated 2026-11-12T22:07:40 by `python -m src.compare_models eu_v7 eu_v8`; the eu_v8 test cars (50,967, its cleaning and split), each model with its own generation table and badge rules_

## full form

| cars | n | MAE eu_v7 | MAE eu_v8 | change | MdAPE eu_v7 | MdAPE eu_v8 | 80% band covers (eu_v8) |
|---|---|---|---|---|---|---|---|
| all test cars | 50,967 | EUR 3,499 | EUR 3,487 | -0.3% | 7.67% | 7.63% | 80.1% |
| test under both splits (fair for both models) | 50,268 | EUR 3,497 | EUR 3,477 | -0.6% | 7.72% | 7.67% | 80.1% |
| dataset as24 | 15,363 | EUR 5,078 | EUR 5,025 | -1.0% | 7.43% | 7.33% | 80.7% |
| dataset de2023 | 35,604 | EUR 2,818 | EUR 2,823 | +0.2% | 7.77% | 7.78% | 79.8% |
| VW / Skoda / Seat / Opel | 11,311 | EUR 1,971 | EUR 1,968 | -0.1% | 7.75% | 7.74% | 78.5% |
| BMW / Mercedes / Audi / Porsche | 23,386 | EUR 4,774 | EUR 4,745 | -0.6% | 7.82% | 7.79% | 80.6% |
| other brands | 16,270 | EUR 2,728 | EUR 2,734 | +0.2% | 7.37% | 7.35% | 80.4% |
| changeover-year cars, all brands | 3,223 | EUR 3,471 | EUR 3,468 | -0.1% | 8.63% | 8.47% | 80.2% |
| changeover-year cars, VW / Skoda / Seat / Opel | 1,015 | EUR 1,843 | EUR 1,848 | +0.2% | 8.89% | 9.01% | 78.4% |
| age 0-2y | 12,253 | EUR 5,259 | EUR 5,231 | -0.5% | 6.10% | 6.05% | 81.1% |
| age 3-5y | 15,067 | EUR 3,368 | EUR 3,362 | -0.2% | 6.63% | 6.54% | 80.8% |
| age 6-10y | 13,388 | EUR 2,854 | EUR 2,844 | -0.4% | 7.76% | 7.72% | 80.0% |
| age 11-20y | 8,906 | EUR 2,287 | EUR 2,287 | +0.0% | 13.52% | 13.26% | 78.0% |
| age 20y+ | 1,353 | EUR 3,372 | EUR 3,354 | -0.5% | 21.77% | 22.09% | 77.5% |

## minimal form

| cars | n | MAE eu_v7 | MAE eu_v8 | change | MdAPE eu_v7 | MdAPE eu_v8 | 80% band covers (eu_v8) |
|---|---|---|---|---|---|---|---|
| all test cars | 50,967 | EUR 4,466 | EUR 4,442 | -0.5% | 10.68% | 10.63% | 80.1% |
| test under both splits (fair for both models) | 50,268 | EUR 4,454 | EUR 4,428 | -0.6% | 10.72% | 10.66% | 80.1% |
| dataset as24 | 15,363 | EUR 6,415 | EUR 6,364 | -0.8% | 9.68% | 9.62% | 81.0% |
| dataset de2023 | 35,604 | EUR 3,624 | EUR 3,612 | -0.3% | 11.17% | 11.08% | 79.8% |
| VW / Skoda / Seat / Opel | 11,311 | EUR 2,581 | EUR 2,561 | -0.8% | 11.38% | 11.36% | 78.4% |
| BMW / Mercedes / Audi / Porsche | 23,386 | EUR 5,974 | EUR 5,942 | -0.5% | 10.54% | 10.50% | 80.8% |
| other brands | 16,270 | EUR 3,607 | EUR 3,594 | -0.4% | 10.46% | 10.36% | 80.4% |
| changeover-year cars, all brands | 3,223 | EUR 4,367 | EUR 4,309 | -1.3% | 11.63% | 11.42% | 80.7% |
| changeover-year cars, VW / Skoda / Seat / Opel | 1,015 | EUR 2,268 | EUR 2,253 | -0.7% | 12.04% | 11.86% | 79.8% |
| age 0-2y | 12,253 | EUR 6,839 | EUR 6,771 | -1.0% | 8.71% | 8.63% | 80.0% |
| age 3-5y | 15,067 | EUR 4,396 | EUR 4,380 | -0.4% | 9.51% | 9.51% | 80.6% |
| age 6-10y | 13,388 | EUR 3,647 | EUR 3,649 | +0.1% | 10.80% | 10.83% | 80.1% |
| age 11-20y | 8,906 | EUR 2,628 | EUR 2,616 | -0.5% | 16.44% | 16.38% | 79.7% |
| age 20y+ | 1,353 | EUR 3,935 | EUR 3,890 | -1.2% | 26.52% | 25.64% | 78.7% |

