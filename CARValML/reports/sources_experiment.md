# Second dataset: does it help?

_generated 2026-10-17T23:58:42 by `python -m src.experiment_sources`; fit on train, scored on val_

## val: as24, full form

| variant | n | MAE | MdAPE | R2 | within 10% | fit s |
|---|---|---|---|---|---|---|
| A  AutoScout24 only | 16,173 | EUR 5,528 | 7.9% | 0.942 | 60.3% | 24 |
| B  both, eu_v6 settings | 16,173 | EUR 5,888 | 8.3% | 0.933 | 57.8% | 42 |
| C  both, bigger model (1500 trees, depth 10) | 16,173 | EUR 5,408 | 7.7% | 0.948 | 60.8% | 148 |
| D  both, German rows weight 0.5 | 16,173 | EUR 5,771 | 8.2% | 0.935 | 58.8% | 42 |
| E  AutoScout24 only, bigger model | 16,173 | EUR 5,281 | 7.6% | 0.950 | 62.2% | 61 |
| F  both, biggest model (3000 trees, depth 10) | 16,173 | EUR 5,292 | 7.6% | 0.951 | 61.7% | 243 |

## val: as24, minimal form

| variant | n | MAE | MdAPE | R2 | within 10% | fit s |
|---|---|---|---|---|---|---|
| A  AutoScout24 only | 16,173 | EUR 6,866 | 9.9% | 0.913 | 50.3% | 24 |
| B  both, eu_v6 settings | 16,173 | EUR 7,291 | 10.4% | 0.897 | 48.2% | 42 |
| C  both, bigger model (1500 trees, depth 10) | 16,173 | EUR 6,745 | 9.8% | 0.921 | 51.0% | 148 |
| D  both, German rows weight 0.5 | 16,173 | EUR 7,113 | 10.2% | 0.903 | 49.2% | 42 |
| E  AutoScout24 only, bigger model | 16,173 | EUR 6,667 | 9.6% | 0.919 | 51.4% | 61 |
| F  both, biggest model (3000 trees, depth 10) | 16,173 | EUR 6,643 | 9.7% | 0.925 | 51.3% | 243 |

## val: de2023, full form

| variant | n | MAE | MdAPE | R2 | within 10% | fit s |
|---|---|---|---|---|---|---|
| A  AutoScout24 only | 35,350 | EUR 5,962 | 17.3% | 0.765 | 28.9% | 24 |
| B  both, eu_v6 settings | 35,350 | EUR 3,221 | 8.6% | 0.910 | 56.0% | 42 |
| C  both, bigger model (1500 trees, depth 10) | 35,350 | EUR 2,986 | 7.9% | 0.925 | 58.9% | 148 |
| D  both, German rows weight 0.5 | 35,350 | EUR 3,263 | 8.6% | 0.906 | 55.7% | 42 |
| E  AutoScout24 only, bigger model | 35,350 | EUR 5,892 | 17.5% | 0.786 | 28.3% | 61 |
| F  both, biggest model (3000 trees, depth 10) | 35,350 | EUR 2,948 | 7.8% | 0.928 | 59.4% | 243 |

## val: de2023, minimal form

| variant | n | MAE | MdAPE | R2 | within 10% | fit s |
|---|---|---|---|---|---|---|
| A  AutoScout24 only | 35,350 | EUR 7,101 | 20.9% | 0.688 | 24.0% | 24 |
| B  both, eu_v6 settings | 35,350 | EUR 4,276 | 12.3% | 0.856 | 41.9% | 42 |
| C  both, bigger model (1500 trees, depth 10) | 35,350 | EUR 3,855 | 11.3% | 0.898 | 45.1% | 148 |
| D  both, German rows weight 0.5 | 35,350 | EUR 4,366 | 12.5% | 0.839 | 41.4% | 42 |
| E  AutoScout24 only, bigger model | 35,350 | EUR 7,134 | 21.1% | 0.693 | 23.4% | 61 |
| F  both, biggest model (3000 trees, depth 10) | 35,350 | EUR 3,777 | 11.2% | 0.904 | 45.7% | 243 |
