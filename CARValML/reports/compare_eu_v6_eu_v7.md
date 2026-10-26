# eu_v6 vs eu_v7

_generated 2026-10-26T16:29:26 by `python -m src.compare_models eu_v6 eu_v7`; same test cars, each model with its own generation table_

## full form

| cars | n | MAE eu_v6 | MAE eu_v7 | change | MdAPE eu_v6 | MdAPE eu_v7 | 80% band covers (eu_v7) |
|---|---|---|---|---|---|---|---|
| all test cars | 51,864 | EUR 3,595 | EUR 3,617 | +0.6% | 7.65% | 7.67% | 80.4% |
| dataset as24 | 16,158 | EUR 5,148 | EUR 5,201 | +1.0% | 7.36% | 7.37% | 81.1% |
| dataset de2023 | 35,706 | EUR 2,892 | EUR 2,901 | +0.3% | 7.81% | 7.80% | 80.0% |
| VW / Skoda / Seat / Opel | 11,334 | EUR 1,973 | EUR 1,984 | +0.6% | 7.80% | 7.74% | 78.7% |
| BMW / Mercedes / Audi / Porsche | 24,045 | EUR 4,931 | EUR 4,970 | +0.8% | 7.80% | 7.80% | 80.9% |
| other brands | 16,485 | EUR 2,763 | EUR 2,767 | +0.2% | 7.40% | 7.38% | 80.8% |
| changeover-year cars, all brands | 3,307 | EUR 3,580 | EUR 3,591 | +0.3% | 8.46% | 8.54% | 80.3% |
| changeover-year cars, VW / Skoda / Seat / Opel | 1,015 | EUR 1,820 | EUR 1,805 | -0.8% | 9.48% | 8.89% | 78.7% |
| age 0-2y | 13,043 | EUR 5,311 | EUR 5,376 | +1.2% | 5.98% | 6.11% | 81.7% |
| age 3-5y | 15,072 | EUR 3,438 | EUR 3,440 | +0.0% | 6.60% | 6.64% | 81.1% |
| age 6-10y | 13,414 | EUR 2,962 | EUR 2,974 | +0.4% | 7.75% | 7.77% | 79.8% |
| age 11-20y | 8,962 | EUR 2,333 | EUR 2,344 | +0.4% | 13.43% | 13.58% | 78.5% |
| age 20y+ | 1,373 | EUR 3,446 | EUR 3,466 | +0.6% | 22.32% | 22.16% | 77.8% |

## minimal form

| cars | n | MAE eu_v6 | MAE eu_v7 | change | MdAPE eu_v6 | MdAPE eu_v7 | 80% band covers (eu_v7) |
|---|---|---|---|---|---|---|---|
| all test cars | 51,864 | EUR 4,584 | EUR 4,599 | +0.3% | 10.65% | 10.66% | 80.4% |
| dataset as24 | 16,158 | EUR 6,526 | EUR 6,558 | +0.5% | 9.59% | 9.60% | 81.4% |
| dataset de2023 | 35,706 | EUR 3,705 | EUR 3,713 | +0.2% | 11.22% | 11.22% | 79.9% |
| VW / Skoda / Seat / Opel | 11,334 | EUR 2,591 | EUR 2,595 | +0.2% | 11.53% | 11.43% | 78.4% |
| BMW / Mercedes / Audi / Porsche | 24,045 | EUR 6,140 | EUR 6,198 | +0.9% | 10.43% | 10.50% | 80.9% |
| other brands | 16,485 | EUR 3,683 | EUR 3,646 | -1.0% | 10.45% | 10.46% | 81.0% |
| changeover-year cars, all brands | 3,307 | EUR 4,459 | EUR 4,506 | +1.0% | 11.48% | 11.52% | 80.7% |
| changeover-year cars, VW / Skoda / Seat / Opel | 1,015 | EUR 2,261 | EUR 2,231 | -1.3% | 12.38% | 12.27% | 80.0% |
| age 0-2y | 13,043 | EUR 6,944 | EUR 6,945 | +0.0% | 8.53% | 8.62% | 80.8% |
| age 3-5y | 15,072 | EUR 4,478 | EUR 4,477 | -0.0% | 9.65% | 9.55% | 80.6% |
| age 6-10y | 13,414 | EUR 3,757 | EUR 3,785 | +0.7% | 10.75% | 10.81% | 80.2% |
| age 11-20y | 8,962 | EUR 2,651 | EUR 2,690 | +1.5% | 16.52% | 16.55% | 79.8% |
| age 20y+ | 1,373 | EUR 4,007 | EUR 4,085 | +2.0% | 26.58% | 27.28% | 79.7% |

