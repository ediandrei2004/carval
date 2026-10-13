# Full evaluation (2026-10-13T14:42:20)

Every version fit on **train** only; scored on val and test. eu_v1 is scored the way the app served it
(form fields only). Minimal form = make/model (+ variant)/year/km.

## Versions side by side

| version | split | scenario | n | mae | rmse | r2 | mape | mdape | within_10 | within_20 |
|---|---|---|---|---|---|---|---|---|---|---|
| eu_v1 | val | full form | 16173 | 8,472.1 | 18,227.8 | 0.872 | 16.0 | 10.7 | 47.2 | 76.5 |
| eu_v1 | val | minimal form | 16173 | 18,493.9 | 36,961.7 | 0.475 | 36.3 | 24.8 | 21.3 | 41.8 |
| eu_v1 | test | full form | 16158 | 8,383.9 | 18,839.7 | 0.857 | 15.6 | 10.6 | 47.9 | 76.9 |
| eu_v1 | test | minimal form | 16158 | 18,044.0 | 36,249.2 | 0.472 | 35.4 | 24.4 | 22.8 | 42.5 |
| eu_v2 | val | full form | 16173 | 5,940.5 | 12,316.3 | 0.942 | 12.1 | 8.4 | 57.1 | 85.2 |
| eu_v2 | val | minimal form | 16173 | 15,286.6 | 31,207.8 | 0.626 | 35.1 | 22.1 | 25.0 | 46.2 |
| eu_v2 | test | full form | 16158 | 5,868.7 | 13,237.6 | 0.930 | 11.7 | 8.3 | 57.9 | 85.4 |
| eu_v2 | test | minimal form | 16158 | 14,887.4 | 30,533.0 | 0.625 | 34.2 | 21.5 | 26.3 | 47.2 |
| eu_v3 | val | full form | 16173 | 6,056.4 | 12,544.3 | 0.940 | 12.2 | 8.6 | 56.3 | 84.8 |
| eu_v3 | val | minimal form | 16173 | 9,128.9 | 19,135.2 | 0.859 | 17.5 | 12.6 | 40.8 | 70.2 |
| eu_v3 | test | full form | 16158 | 5,988.7 | 13,448.4 | 0.927 | 11.9 | 8.5 | 56.9 | 84.9 |
| eu_v3 | test | minimal form | 16158 | 8,898.8 | 19,202.2 | 0.852 | 17.0 | 12.3 | 41.8 | 70.7 |
| eu_v4 | val | full form | 16173 | 5,571.8 | 11,420.6 | 0.950 | 11.6 | 8.2 | 58.6 | 86.9 |
| eu_v4 | val | minimal form | 16173 | 6,868.6 | 14,212.5 | 0.922 | 14.5 | 10.2 | 49.2 | 79.4 |
| eu_v4 | test | full form | 16158 | 5,514.0 | 11,869.2 | 0.943 | 11.3 | 8.1 | 59.0 | 86.9 |
| eu_v4 | test | minimal form | 16158 | 6,766.1 | 14,220.0 | 0.919 | 14.0 | 10.1 | 49.7 | 79.3 |
| naive median | val | make/model/year | 16173 | 9,773.7 | 21,285.0 | 0.826 | 20.3 | 12.8 | 40.6 | 68.0 |
| naive median | test | make/model/year | 16158 | 9,621.9 | 21,676.6 | 0.811 | 19.0 | 12.7 | 41.3 | 68.5 |

## Test breakdowns (full form, MdAPE %)

### brand

| brand | n | eu_v1 MdAPE | eu_v2 MdAPE | eu_v3 MdAPE | eu_v4 MdAPE | naive median MdAPE |
|---|---|---|---|---|---|---|
| BMW | 5554 | 10.8 | 9.1 | 9.4 | 8.9 | 14.2 |
| Porsche | 3552 | 13.2 | 7.8 | 8.1 | 7.5 | 13.6 |
| Mercedes-Benz | 2278 | 8.6 | 6.7 | 7.0 | 7.1 | 10.2 |
| Audi | 2076 | 8.4 | 7.6 | 7.5 | 7.2 | 9.3 |
| Alfa Romeo | 1069 | 8.6 | 8.4 | 8.3 | 8.4 | 13.5 |
| Suzuki | 639 | 9.8 | 8.5 | 9.1 | 8.8 | 11.4 |
| other brands | 524 | 15.4 | 12.5 | 12.1 | 12.4 | 18.4 |
| Volvo | 466 | 13.0 | 10.9 | 11.4 | 10.6 | 16.7 |

### age_band

| age_band | n | eu_v1 MdAPE | eu_v2 MdAPE | eu_v3 MdAPE | eu_v4 MdAPE | naive median MdAPE |
|---|---|---|---|---|---|---|
| 6-10y | 5430 | 10.6 | 8.3 | 8.5 | 8.0 | 12.6 |
| 0-2y | 4992 | 8.5 | 7.2 | 7.4 | 7.1 | 10.0 |
| 3-5y | 2974 | 9.4 | 7.6 | 8.0 | 7.7 | 12.8 |
| 11-20y | 2137 | 18.3 | 11.9 | 11.7 | 11.4 | 19.6 |
| 20y+ | 625 | 31.3 | 18.2 | 17.6 | 17.3 | 30.8 |

### price_band

| price_band | n | eu_v1 MdAPE | eu_v2 MdAPE | eu_v3 MdAPE | eu_v4 MdAPE | naive median MdAPE |
|---|---|---|---|---|---|---|
| 25-50k | 5205 | 9.5 | 7.7 | 8.0 | 7.7 | 10.9 |
| 50-100k | 4386 | 10.0 | 7.2 | 7.5 | 7.0 | 10.4 |
| 10-25k | 3405 | 8.4 | 8.9 | 8.9 | 8.7 | 13.6 |
| 100k+ | 1956 | 15.9 | 8.7 | 9.1 | 8.3 | 15.9 |
| <10k | 1206 | 26.4 | 18.7 | 18.2 | 18.0 | 32.9 |

### rare

| rare | n | eu_v1 MdAPE | eu_v2 MdAPE | eu_v3 MdAPE | eu_v4 MdAPE | naive median MdAPE |
|---|---|---|---|---|---|---|
| common model | 14406 | 10.2 | 8.0 | 8.3 | 7.9 | 12.5 |
| rare model (<200 train rows) | 1752 | 14.7 | 11.2 | 11.0 | 10.6 | 15.2 |

## Unseen-model test

25 model lines (100-2,000 listings, spread across sizes). Each is removed from training,
then all its listings are priced. Median over lines:

| version | median MdAPE | median within ±10% |
|---|---|---|
| eu_v3 | 16.6% | 31.5% |
| eu_v4 | 16.6% | 32.3% |

| make | model_line | n | eu_v3 MdAPE | eu_v3 within10 | eu_v4 MdAPE | eu_v4 within10 |
|---|---|---|---|---|---|---|
| smart | forTwo | 101 | 16.6 | 35.6 | 16.7 | 32.7 |
| BMW | XM | 108 | 13.6 | 31.5 | 20.5 | 25.9 |
| Hyundai | i10 | 112 | 9.9 | 51.8 | 19.0 | 23.2 |
| Hyundai | iX35 | 121 | 14.3 | 35.5 | 9.9 | 50.4 |
| Mercedes-Benz | EQE | 145 | 20.4 | 25.5 | 14.8 | 37.9 |
| BMW | i4 | 162 | 35.3 | 9.9 | 28.4 | 11.7 |
| Volvo | V90 | 172 | 11.6 | 43.6 | 10.9 | 46.5 |
| Mercedes-Benz | Citan | 175 | 21.8 | 22.9 | 53.4 | 2.9 |
| Honda | Jazz | 187 | 13.9 | 36.4 | 17.6 | 25.7 |
| Alfa Romeo | 159 | 203 | 32.2 | 23.6 | 33.8 | 14.8 |
| Honda | CR-V | 228 | 21.0 | 21.5 | 16.4 | 29.8 |
| BMW | i3 | 236 | 66.6 | 1.695 | 41.7 | 6.8 |
| Audi | A6 e-tron | 304 | 6.7 | 70.1 | 7.0 | 68.1 |
| Mercedes-Benz | S-Class | 339 | 23.6 | 15.9 | 20.4 | 15.6 |
| Audi | Q8 e-tron | 373 | 39.2 | 15.5 | 74.7 | 3.2 |
| BMW | Z4 | 428 | 11.9 | 42.8 | 10.4 | 48.1 |
| Volvo | V40 | 476 | 19.4 | 27.3 | 11.2 | 45.2 |
| BMW | 8 Series | 496 | 16.6 | 30.8 | 18.1 | 30.8 |
| BMW | 6 Series | 517 | 12.2 | 41.2 | 16.6 | 32.3 |
| Mercedes-Benz | GLB | 654 | 8.4 | 59.8 | 7.1 | 68.8 |
| Mercedes-Benz | V-Class | 763 | 36.8 | 0.131 | 42.4 | 0.262 |
| Alfa Romeo | Giulia | 876 | 11.9 | 42.2 | 10.3 | 48.5 |
| BMW | X6 | 1051 | 19.5 | 21.6 | 14.1 | 34.6 |
| Suzuki | Swift | 1161 | 13.3 | 38.6 | 9.7 | 51.7 |
| Audi | A5 | 1228 | 8.9 | 55.5 | 6.0 | 69.7 |
