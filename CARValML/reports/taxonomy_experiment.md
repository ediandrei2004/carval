# Taxonomy experiment (2026-10-12T20:16:50)

eu_v3 + taxonomy features, fit on train, scored on **val**.
Minimal form = make/model/year/km + the taxonomy (the car's identity).
Rare models = model families with < 200 training rows.

## full form

| variant | scenario | n | mae | mape | mdape | within_10 | within_20 |
|---|---|---|---|---|---|---|---|
| base (eu_v3) | full form | 16173 | 6,056.4 | 12.2 | 8.6 | 56.3 | 84.8 |
| + class (brand tier, segment) | full form | 16173 | 5,861.8 | 11.8 | 8.4 | 57.8 | 85.7 |
| + variant tier | full form | 16173 | 5,818.4 | 12.0 | 8.5 | 56.9 | 85.3 |
| + model line | full form | 16173 | 5,962.9 | 12.1 | 8.6 | 56.9 | 85.1 |
| + all taxonomy | full form | 16173 | 5,627.6 | 11.7 | 8.3 | 58.2 | 86.5 |

## minimal form

| variant | scenario | n | mae | mape | mdape | within_10 | within_20 |
|---|---|---|---|---|---|---|---|
| base (eu_v3) | minimal form | 16173 | 9,128.9 | 17.5 | 12.6 | 40.8 | 70.2 |
| + class (brand tier, segment) | minimal form | 16173 | 8,741.5 | 16.5 | 11.8 | 43.1 | 72.8 |
| + variant tier | minimal form | 16173 | 7,453.8 | 15.6 | 11.2 | 45.6 | 75.8 |
| + model line | minimal form | 16173 | 9,021.6 | 17.3 | 12.5 | 41.1 | 70.8 |
| + all taxonomy | minimal form | 16173 | 6,928.7 | 14.5 | 10.3 | 48.7 | 78.6 |

## rare models (full form)

| variant | scenario | n | mae | mape | mdape | within_10 | within_20 |
|---|---|---|---|---|---|---|---|
| base (eu_v3) | rare models (full form) | 1774 | 7,144.0 | 18.5 | 11.5 | 44.6 | 71.2 |
| + class (brand tier, segment) | rare models (full form) | 1774 | 7,032.2 | 18.0 | 10.8 | 47.3 | 71.8 |
| + variant tier | rare models (full form) | 1774 | 6,929.5 | 18.2 | 11.2 | 46.1 | 71.8 |
| + model line | rare models (full form) | 1774 | 6,920.0 | 18.4 | 11.2 | 46.0 | 72.5 |
| + all taxonomy | rare models (full form) | 1774 | 6,875.5 | 17.9 | 10.4 | 47.7 | 72.3 |
