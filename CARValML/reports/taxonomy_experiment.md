# Taxonomy experiment (2026-10-12T20:26:35)

eu_v3 + taxonomy features, fit on train, scored on **val**.
Minimal form = make/model/year/km + the taxonomy (the car's identity).
Rare models = model families with < 200 training rows.

## full form

| variant | scenario | n | mae | mape | mdape | within_10 | within_20 |
|---|---|---|---|---|---|---|---|
| base (eu_v3) | full form | 16173 | 6,056.4 | 12.2 | 8.6 | 56.3 | 84.8 |
| + class (brand tier, segment) | full form | 16173 | 5,876.0 | 11.9 | 8.4 | 57.5 | 85.7 |
| + variant tier | full form | 16173 | 5,818.4 | 12.0 | 8.5 | 56.9 | 85.3 |
| + model line | full form | 16173 | 5,962.9 | 12.1 | 8.6 | 56.9 | 85.1 |
| + all taxonomy | full form | 16173 | 5,585.7 | 11.7 | 8.3 | 58.1 | 86.5 |

## minimal form

| variant | scenario | n | mae | mape | mdape | within_10 | within_20 |
|---|---|---|---|---|---|---|---|
| base (eu_v3) | minimal form | 16173 | 9,128.9 | 17.5 | 12.6 | 40.8 | 70.2 |
| + class (brand tier, segment) | minimal form | 16173 | 8,783.3 | 16.6 | 11.9 | 43.0 | 72.6 |
| + variant tier | minimal form | 16173 | 7,453.8 | 15.6 | 11.2 | 45.6 | 75.8 |
| + model line | minimal form | 16173 | 9,021.6 | 17.3 | 12.5 | 41.1 | 70.8 |
| + all taxonomy | minimal form | 16173 | 6,926.5 | 14.6 | 10.3 | 48.8 | 78.7 |

## rare models (full form)

| variant | scenario | n | mae | mape | mdape | within_10 | within_20 |
|---|---|---|---|---|---|---|---|
| base (eu_v3) | rare models (full form) | 1774 | 7,144.0 | 18.5 | 11.5 | 44.6 | 71.2 |
| + class (brand tier, segment) | rare models (full form) | 1774 | 6,979.5 | 18.1 | 10.9 | 46.7 | 72.0 |
| + variant tier | rare models (full form) | 1774 | 6,929.5 | 18.2 | 11.2 | 46.1 | 71.8 |
| + model line | rare models (full form) | 1774 | 6,920.0 | 18.4 | 11.2 | 46.0 | 72.5 |
| + all taxonomy | rare models (full form) | 1774 | 6,778.9 | 17.8 | 10.7 | 47.9 | 72.7 |
