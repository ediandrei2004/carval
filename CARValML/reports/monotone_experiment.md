# Mileage rule: does it cost accuracy?

_generated 2026-10-26T14:04:11 by `python -m src.experiment_monotone`; eu_v7 settings fit on train, scored on val_

## Accuracy

| model | form | cars | n | MAE | MdAPE |
|---|---|---|---|---|---|
| without rule | full form | all | 51,523 | EUR 3,676 | 7.79% |
| without rule | full form | as24 | 16,173 | EUR 5,314 | 7.65% |
| without rule | full form | de2023 | 35,350 | EUR 2,927 | 7.86% |
| without rule | minimal form | all | 51,523 | EUR 4,678 | 10.64% |
| without rule | minimal form | as24 | 16,173 | EUR 6,662 | 9.65% |
| without rule | minimal form | de2023 | 35,350 | EUR 3,770 | 11.14% |
| with rule | full form | all | 51,523 | EUR 3,753 | 7.87% |
| with rule | full form | as24 | 16,173 | EUR 5,433 | 7.81% |
| with rule | full form | de2023 | 35,350 | EUR 2,985 | 7.90% |
| with rule | minimal form | all | 51,523 | EUR 4,742 | 10.72% |
| with rule | minimal form | as24 | 16,173 | EUR 6,835 | 9.97% |
| with rule | minimal form | de2023 | 35,350 | EUR 3,785 | 11.11% |

## Price curves (500 validation cars, 0-300k km)

| model | curves going up > 0.5% | largest single rise |
|---|---|---|
| without rule | 471 of 500 | 192.3% |
| with rule | 388 of 500 | 262.8% |

## 2012 Audi RS 5 (450 hp)

| km | 0k | 50k | 100k | 150k | 200k | 250k | 300k |
|---|---|---|---|---|---|---|---|
| without rule | EUR 38,366 | EUR 42,071 | EUR 30,687 | EUR 32,982 | EUR 25,795 | EUR 23,478 | EUR 21,699 |
| with rule | EUR 29,861 | EUR 42,722 | EUR 32,792 | EUR 28,656 | EUR 23,387 | EUR 18,892 | EUR 16,460 |
