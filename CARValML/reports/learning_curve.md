# Learning curve: would more data help?

_generated 2026-10-18T18:57:30 by `python -m src.experiment_learning_curve`; eu_v6 settings, nested random subsets of the training split, scored on the full validation split (GPU)_

![learning curve](figures/learning_curve.png)

## Median % error (MdAPE), full form

| cars | n | 24k | 61k | 121k | 182k | 242k |
|---|---|---|---|---|---|---|
| all cars | 51,523 | 8.89% | 8.27% | 7.97% | 7.82% | 7.73% |
| source as24 | 16,173 | 8.58% | 7.99% | 7.75% | 7.60% | 7.55% |
| source de2023 | 35,350 | 9.03% | 8.42% | 8.08% | 7.91% | 7.81% |
| 200+ | 35,292 | 8.17% | 7.73% | 7.46% | 7.37% | 7.31% |
| 50-199 | 11,885 | 10.06% | 8.93% | 8.74% | 8.45% | 8.29% |
| 10-49 | 3,548 | 13.14% | 11.52% | 10.48% | 10.10% | 10.01% |
| under 10 | 798 | 21.87% | 19.95% | 17.27% | 17.30% | 16.06% |

## Median % error (MdAPE), minimal form

| cars | n | 24k | 61k | 121k | 182k | 242k |
|---|---|---|---|---|---|---|
| all cars | 51,523 | 11.77% | 11.18% | 10.90% | 10.72% | 10.65% |
| source as24 | 16,173 | 10.47% | 9.90% | 9.74% | 9.68% | 9.62% |
| source de2023 | 35,350 | 12.46% | 11.79% | 11.49% | 11.28% | 11.17% |
| 200+ | 35,292 | 11.05% | 10.66% | 10.48% | 10.38% | 10.31% |
| 50-199 | 11,885 | 12.50% | 11.59% | 11.13% | 10.94% | 10.82% |
| 10-49 | 3,548 | 16.92% | 14.68% | 13.82% | 12.91% | 12.57% |
| under 10 | 798 | 27.59% | 24.76% | 22.07% | 21.30% | 20.37% |

## MAE, full form

| cars | 24k | 61k | 121k | 182k | 242k |
|---|---|---|---|---|---|
| all cars | EUR 4,307 | EUR 3,977 | EUR 3,803 | EUR 3,730 | EUR 3,680 |
| 200+ | EUR 3,525 | EUR 3,357 | EUR 3,241 | EUR 3,195 | EUR 3,174 |
| 50-199 | EUR 5,121 | EUR 4,536 | EUR 4,412 | EUR 4,314 | EUR 4,239 |
| 10-49 | EUR 7,167 | EUR 6,284 | EUR 5,840 | EUR 5,706 | EUR 5,603 |
| under 10 | EUR 14,034 | EUR 12,791 | EUR 10,543 | EUR 9,905 | EUR 9,162 |

## Extrapolation (rough)

Power law MdAPE(n) = floor + b·n^-c fitted to the five points per group. Five points and a fixed model size make this a rough guide, not a prediction; the floor is the error no amount of this kind of data removes (condition, equipment, seller pricing).

| cars | now | with 2× the data | with 1M listings | estimated floor |
|---|---|---|---|---|
| all cars | 7.73% | 7.56% | 7.50% | 7.13% |
| 200+ | 7.31% | 7.17% | 7.12% | 6.81% |
| 50-199 | 8.29% | 8.21% | 8.16% | 8.01% |
| 10-49 | 10.01% | 9.47% | 9.29% | 8.32% |
| under 10 | 16.06% | 14.83% | 14.12% | not identifiable (too noisy) |
