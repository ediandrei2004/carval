# eu_v10 candidates, repeated with different seeds (val, 2026-12-23)

Is eu_v10 ready to train? Every candidate change, repeated with several random seeds (2026-12-23).

The size and country tests of 2026-12-22 showed gains of 0.4-0.9% from ONE fit each, small enough
to be luck. Here each setup is fitted with several seeds (XGBoost's row / column sampling and the
field dropout both follow the seed), on train only, and all are scored on the same val cars:

    eu_v9        as live                      + size       catalog size and weight
    + country    NL / AT / FR to German level
    eu_v10       no listing_year + size + country + "over twice similar cars" rule + Opel drafts
    eu_v10 NL+AT the same without the French adjustment

Scoring: every val car of eu_v9's frame, at its own country's price level (predictions of an
indexed model times the car's country factor). The rows the new rule would drop stay in, so the
rule can't flatter itself; a second line leaves them out for every setup.

Seeds: 3. Cells: mean MAE in EUR, mean change against eu_v9 with the same seed, and [lowest, highest] change.

## full form

| cars | n | eu_v9 | + size | + country | eu_v10 | eu_v10 NL+AT |
|---|---:|---:|---:|---:|---:|---:|
| all | 50,506 | 3,476 | 3,446 (-0.9% [-1.1, -0.6]) | 3,358 (-3.4% [-3.6, -3.2]) | 3,333 (-4.1% [-4.4, -3.9]) | 3,335 (-4.0% [-4.2, -3.9]) |
| all, without the rows the new rules drop | 50,396 | 3,406 | 3,376 (-0.9% [-1.1, -0.6]) | 3,287 (-3.5% [-3.7, -3.2]) | 3,262 (-4.2% [-4.6, -4.0]) | 3,264 (-4.2% [-4.3, -4.0]) |
| German cars | 41,341 | 3,032 | 3,004 (-0.9% [-1.2, -0.6]) | 3,001 (-1.0% [-1.1, -0.8]) | 2,983 (-1.6% [-1.8, -1.5]) | 2,979 (-1.7% [-2.0, -1.5]) |
| German cars, without those rows | 41,238 | 2,947 | 2,918 (-1.0% [-1.2, -0.6]) | 2,915 (-1.1% [-1.2, -0.8]) | 2,896 (-1.7% [-1.9, -1.6]) | 2,893 (-1.8% [-2.1, -1.6]) |
| NL | 1,956 | 6,726 | 6,728 (+0.0% [-0.7, +0.8]) | 5,152 (-23.4% [-24.1, -22.7]) | 5,075 (-24.5% [-25.0, -24.1]) | 5,173 (-23.1% [-23.7, -22.5]) |
| AT | 983 | 7,356 | 7,255 (-1.4% [-1.9, -0.9]) | 5,124 (-30.3% [-31.6, -28.8]) | 5,072 (-31.0% [-32.1, -29.9]) | 5,119 (-30.4% [-30.7, -30.1]) |
| FR | 806 | 7,293 | 7,136 (-2.1% [-3.5, -1.2]) | 7,409 (+1.6% [+0.8, +2.2]) | 7,389 (+1.3% [-0.6, +2.7]) | 7,612 (+4.4% [+3.7, +4.9]) |
| IT + ES + BE | 5,341 | 4,391 | 4,363 (-0.6% [-1.0, -0.0]) | 4,476 (+1.9% [+1.6, +2.4]) | 4,426 (+0.8% [+0.2, +1.2]) | 4,399 (+0.2% [-0.2, +0.8]) |
| Opel Vectra / Antara / Agila / Signum | 47 | 846 | 897 (+6.1% [+4.4, +7.9]) | 865 (+2.3% [-4.1, +6.7]) | 945 (+11.7% [+9.1, +13.4]) | 914 (+8.0% [+3.5, +15.5]) |

## minimal form

| cars | n | eu_v9 | + size | + country | eu_v10 | eu_v10 NL+AT |
|---|---:|---:|---:|---:|---:|---:|
| all | 50,506 | 4,416 | 4,383 (-0.8% [-1.0, -0.6]) | 4,285 (-3.0% [-3.3, -2.7]) | 4,247 (-3.8% [-4.0, -3.5]) | 4,268 (-3.3% [-3.5, -3.2]) |
| all, without the rows the new rules drop | 50,396 | 4,349 | 4,316 (-0.8% [-1.0, -0.6]) | 4,218 (-3.0% [-3.3, -2.8]) | 4,180 (-3.9% [-4.1, -3.6]) | 4,201 (-3.4% [-3.5, -3.3]) |
| German cars | 41,341 | 3,918 | 3,886 (-0.8% [-1.1, -0.5]) | 3,897 (-0.5% [-0.8, -0.3]) | 3,866 (-1.3% [-1.4, -1.2]) | 3,873 (-1.1% [-1.3, -1.0]) |
| German cars, without those rows | 41,238 | 3,835 | 3,804 (-0.8% [-1.1, -0.5]) | 3,815 (-0.5% [-0.8, -0.3]) | 3,783 (-1.4% [-1.5, -1.2]) | 3,790 (-1.2% [-1.4, -1.0]) |
| NL | 1,956 | 8,126 | 8,146 (+0.2% [-0.5, +0.8]) | 6,046 (-25.6% [-26.1, -24.9]) | 5,968 (-26.6% [-27.0, -26.2]) | 6,051 (-25.5% [-26.2, -24.8]) |
| AT | 983 | 7,851 | 7,732 (-1.5% [-1.9, -1.0]) | 6,038 (-23.1% [-23.7, -22.5]) | 6,009 (-23.5% [-24.3, -23.0]) | 6,030 (-23.2% [-23.4, -23.0]) |
| FR | 806 | 8,842 | 8,836 (-0.1% [-0.8, +0.4]) | 8,653 (-2.1% [-3.3, -1.1]) | 8,483 (-4.1% [-4.6, -3.3]) | 9,273 (+4.9% [+3.4, +6.1]) |
| IT + ES + BE | 5,341 | 5,566 | 5,514 (-0.9% [-1.4, -0.2]) | 5,605 (+0.7% [+0.3, +1.2]) | 5,547 (-0.3% [-1.5, +0.7]) | 5,543 (-0.4% [-1.4, +0.6]) |
| Opel Vectra / Antara / Agila / Signum | 47 | 1,113 | 1,105 (-0.8% [-2.7, +2.9]) | 1,146 (+2.9% [-1.7, +7.4]) | 1,117 (+0.3% [-1.2, +1.3]) | 1,110 (-0.3% [-5.6, +4.0]) |

## What the site would show, by brand

Median (site price / asking price) - 1, full form, mean over seeds. Germany 2023 cars carry their 2025-level price; AutoScout24 cars are real 2025 asking prices (German ones only).

| brand | n 2023 | eu_v9 | eu_v10 | n 2025 DE | eu_v9 | eu_v10 |
|---|---:|---:|---:|---:|---:|---:|
| Ford | 2,616 | -11.5% | -0.0% | 20 | +4.4% | +9.4% |
| Opel | 2,902 | -13.9% | -0.5% | 4 | too few | too few |
| Renault | 1,142 | -11.5% | +0.3% | 2 | too few | too few |
| Volvo | 588 | -6.9% | -0.7% | 166 | +4.3% | -0.3% |
| Alfa Romeo | 194 | -6.9% | -1.3% | 128 | +3.0% | +1.9% |
| Volkswagen | 4,826 | -5.2% | -0.1% | 20 | +6.2% | +6.7% |
| Skoda | 1,958 | -1.6% | -0.2% | 0 | too few | too few |
| Audi | 3,085 | -3.0% | -0.0% | 777 | +2.0% | +0.5% |
| BMW | 2,939 | -3.0% | -0.2% | 2,214 | +3.2% | +1.2% |
| Mercedes-Benz | 3,840 | -2.7% | -0.1% | 1,349 | +1.5% | +0.9% |
| Porsche | 559 | -3.9% | -2.3% | 1,152 | +3.2% | +1.1% |
