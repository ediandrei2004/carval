# VW-group + Opel generations: do they help?

_generated 2026-10-22T20:42:13 by `python -m src.experiment_vw_generations`; eu_v6 fit on train, scored on val; before = old generation table, after = + VW/Skoda/Seat/Opel generations and registration months_

Changeover years = a year in which the model line switched generation (e.g. a 2010 Passat: B6 or B7).

## full form

| cars | n | MAE before | MAE after | change | MdAPE before | MdAPE after |
|---|---|---|---|---|---|---|
| all cars | 51,523 | EUR 3,684 | EUR 3,676 | -0.2% | 7.76% | 7.79% |
| VW / Skoda / Seat / Opel | 11,425 | EUR 1,969 | EUR 1,956 | -0.7% | 7.53% | 7.47% |
|   of which changeover years | 940 | EUR 1,988 | EUR 1,958 | -1.5% | 9.70% | 8.89% |
| other brands | 40,098 | EUR 4,173 | EUR 4,166 | -0.2% | 7.82% | 7.89% |
| changeover years, all brands | 3,256 | EUR 3,839 | EUR 3,799 | -1.0% | 9.10% | 8.92% |

## minimal form

| cars | n | MAE before | MAE after | change | MdAPE before | MdAPE after |
|---|---|---|---|---|---|---|
| all cars | 51,523 | EUR 4,677 | EUR 4,678 | +0.0% | 10.64% | 10.64% |
| VW / Skoda / Seat / Opel | 11,425 | EUR 2,603 | EUR 2,585 | -0.7% | 11.09% | 10.92% |
|   of which changeover years | 940 | EUR 2,523 | EUR 2,458 | -2.6% | 13.19% | 12.55% |
| other brands | 40,098 | EUR 5,267 | EUR 5,274 | +0.1% | 10.54% | 10.56% |
| changeover years, all brands | 3,256 | EUR 4,833 | EUR 4,929 | +2.0% | 11.78% | 11.59% |
