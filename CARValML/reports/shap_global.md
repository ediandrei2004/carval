# Global SHAP importance (eu_v5, test set)

16,158 test listings. TreeSHAP on the median (q50) in log space, columns summed per factor.
Sanity check: bias + contributions reproduce the model output to within 2.8e-05 (log).

## Full form

| factor | mean effect | share of total |
|---|---|---|
| Mileage | ±29.7% | 23.6% |
| Model | ±27.3% | 22.0% |
| Engine | ±21.4% | 17.6% |
| Age | ±17.7% | 14.8% |
| Generation | ±14.3% | 12.2% |
| Version | ±7.6% | 6.6% |
| Gearbox | ±1.5% | 1.4% |
| Drivetrain | ±0.9% | 0.8% |
| Colours | ±0.8% | 0.7% |
| Fuel | ±0.3% | 0.3% |

## Minimal form (make, model, version, year, km only)

| factor | mean effect | share of total |
|---|---|---|
| Model | ±36.4% | 28.6% |
| Mileage | ±31.6% | 25.3% |
| Age | ±18.5% | 15.7% |
| Generation | ±17.6% | 15.0% |
| Version | ±12.1% | 10.5% |
| Engine | ±4.2% | 3.8% |
| Gearbox | ±0.5% | 0.5% |
| Drivetrain | ±0.5% | 0.4% |
| Colours | ±0.1% | 0.1% |
| Fuel | ±0.1% | 0.1% |

![global SHAP](figures/shap_global.png)
