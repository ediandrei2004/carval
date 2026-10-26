# Smoothing price vs mileage: does it cost accuracy?

_generated 2026-10-26T21:09:13 by `python -m src.experiment_mileage_smoothing eu_v7`_

## Choice on val (eu_v7 fit on train, 3,000 val cars, full form)

| variant | MAE | MdAPE | within 10% |
|---|---|---|---|
| raw (no smoothing) | EUR 4,083 | 7.93% | 59.1% |
| grid only, own km not included | EUR 4,382 | 8.15% | 58.2% |
| own km weight 1 | EUR 4,258 | 7.92% | 59.2% |
| own km weight 3 | EUR 4,176 | 7.86% | 59.3% |
| own km weight 10 | EUR 4,117 | 7.90% | 59.2% |
| own km weight 30 | EUR 4,096 | 7.91% | 59.1% |

Reading the price between 10k grid points loses real steps the model learned at round mileages (99,000 vs 100,000 km), so the car's own mileage is always priced exactly and weighted in the fit.

## Test (served model, 4,000 test cars, own km weight 10)

| form | price | MAE | MdAPE | within 10% | 80% band covers | 50% band covers |
|---|---|---|---|---|---|---|
| full form | raw | EUR 3,615 | 7.67% | 60.4% | 80.1% | 50.3% |
| full form | smoothed (own km weight 10) | EUR 3,614 | 7.72% | 60.4% | 80.1% | 50.3% |
| minimal form | raw | EUR 4,601 | 10.73% | 47.1% | 80.8% | 49.3% |
| minimal form | smoothed (own km weight 10) | EUR 4,608 | 10.73% | 46.9% | 80.7% | 49.3% |

| form | raw curves rising > 0.5% somewhere (0-600k km) | median change of a car's price |
|---|---|---|
| full form | 3,888 of 4,000 | 0.00% |
| minimal form | 3,653 of 4,000 | 0.00% |
