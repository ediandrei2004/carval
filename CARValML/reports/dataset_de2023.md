# Germany 2023 dataset: link and coverage report

_generated 2026-10-17T22:57:58 by `python -m src.report_de2023`_

**Source:** *Germany Used Cars Dataset 2023*, Kaggle user wspirat, licence CC0 1.0 (public domain). AutoScout24 Germany listings scraped in 2023. Adapter: `src/data_loading_de2023.py`; catalog link: `src/catalog_link.py`; listing-name aliases: `data/reference/listing_aliases.csv`.

## 1. Cleaning

| step | rows |
|---|---|
| rows in file | 251,079 |
| after dropping broken rows | 250,818 |
| after dropping rows without a model | 248,648 |
| after price/mileage/year filters | 248,240 |
| after removing duplicates | 237,853 |

Broken rows are shifted one column over in the source file; they fail the numeric parses. Missing in this dataset (left unknown, like a blank form field): engine size (filled from the catalog, below), body type, interior colour, equipment, owners, drivetrain (set to 4WD only when the description says quattro / xDrive / 4MATIC / 4MOTION / Allrad / 4x4).

## 2. Catalog link

line = model line in the catalog · phase = a dated facelift phase covers the year (±1) · engine = exactly one catalog displacement fits power (±3%), fuel family and year · ambiguous = several displacements fit (size left unknown) · electric = no displacement to find

| dataset | rows | line | phase | engine | ambiguous | no_match | electric |
|---|---|---|---|---|---|---|---|
| AutoScout24 2025 | 107,951 | 99.9% | 99.5% | 73.9% | 4.9% | 14.4% | 5.8% |
| Germany 2023 | 237,853 | 97.6% | 96.2% | 70.5% | 10.6% | 16.4% | 2.4% |

### Germany 2023 per brand (top 30)

| manufacturer | rows | line | phase | engine | ambiguous | no_match | electric |
|---|---|---|---|---|---|---|---|
| Volkswagen | 32,432 | 97.0% | 94.2% | 67.0% | 16.7% | 14.6% | 1.7% |
| Mercedes-Benz | 26,402 | 99.3% | 98.9% | 70.1% | 16.2% | 12.7% | 1.1% |
| Audi | 20,625 | 99.9% | 99.9% | 82.8% | 8.7% | 6.8% | 1.7% |
| BMW | 19,471 | 100.0% | 100.0% | 83.7% | 8.1% | 5.7% | 2.4% |
| Opel | 19,415 | 96.8% | 96.8% | 70.7% | 16.4% | 11.3% | 1.6% |
| Ford | 17,789 | 94.5% | 91.6% | 51.3% | 9.6% | 38.0% | 1.0% |
| Skoda | 13,174 | 100.0% | 100.0% | 72.1% | 13.2% | 13.0% | 1.7% |
| Seat | 11,074 | 99.7% | 99.2% | 71.1% | 12.4% | 16.2% | 0.2% |
| Renault | 7,953 | 93.8% | 92.1% | 61.3% | 8.0% | 22.3% | 8.3% |
| Toyota | 6,990 | 94.7% | 94.3% | 74.7% | 1.5% | 22.5% | 1.1% |
| Hyundai | 6,641 | 99.3% | 98.8% | 72.2% | 9.5% | 10.1% | 8.1% |
| Peugeot | 5,476 | 94.9% | 91.9% | 81.5% | 4.0% | 11.6% | 2.9% |
| Kia | 5,290 | 99.6% | 95.3% | 55.4% | 6.5% | 33.6% | 4.3% |
| Fiat | 4,236 | 90.0% | 87.8% | 72.1% | 3.3% | 20.1% | 4.4% |
| Mini | 4,207 | 100.0% | 100.0% | 78.3% | 4.7% | 13.4% | 3.6% |
| Volvo | 4,046 | 100.0% | 100.0% | 68.4% | 8.3% | 21.9% | 1.4% |
| Mazda | 4,035 | 100.0% | 96.4% | 73.9% | 2.0% | 21.6% | 2.5% |
| Porsche | 3,849 | 100.0% | 100.0% | 80.3% | 13.2% | 3.0% | 3.6% |
| Citroen | 3,538 | 89.0% | 84.0% | 67.2% | 3.9% | 25.1% | 3.7% |
| Nissan | 3,444 | 90.3% | 90.2% | 62.4% | 9.2% | 22.0% | 6.3% |
| Land Rover | 2,982 | 100.0% | 99.5% | 70.7% | 7.8% | 21.4% | 0.0% |
| Dacia | 2,846 | 99.8% | 99.8% | 65.6% | 4.3% | 27.3% | 2.8% |
| smart | 1,586 | 98.4% | 98.4% | 68.2% | 1.1% | 6.9% | 23.1% |
| Jeep | 1,461 | 100.0% | 100.0% | 61.1% | 2.1% | 35.7% | 1.1% |
| Jaguar | 1,348 | 100.0% | 99.9% | 80.9% | 2.7% | 9.7% | 6.7% |
| Alfa Romeo | 1,333 | 99.2% | 99.2% | 86.2% | 0.1% | 13.6% | 0.0% |
| Mitsubishi | 882 | 99.8% | 72.8% | 29.4% | 3.3% | 67.1% | 0.2% |
| Honda | 753 | 100.0% | 100.0% | 74.6% | 1.5% | 20.2% | 3.7% |
| Maserati | 668 | 96.1% | 95.7% | 86.5% | 0.6% | 12.9% | 0.0% |
| Dodge | 584 | 98.1% | 45.4% | 33.6% | 0.0% | 66.1% | 0.0% |

## 3. Is the engine match right?

Tested on the AutoScout24 2025 data, which states the real displacement:

| | |
|---|---|
| listings with power + fuel (non-electric) | 101,693 |
| matched to one displacement | 79,744 |
| checked against the true size | 75,604 |
| correct within 0.1 L | 97.2% |
| correct within 0.2 L | 98.2% |

Part of the remaining misses are errors in the listings themselves (e.g. a BMW listed with 29.9 L).

## 4. Coverage before → after

Brands with no listings before: **29** (Skoda 13,174, Seat 11,074, Toyota 6,990, Peugeot 5,476, Fiat 4,236, Mini 4,207, Mazda 4,035, Citroen 3,538, Nissan 3,444, Land Rover 2,982, Dacia 2,846, Jeep 1,461, Jaguar 1,348, Dodge 584, Bentley 522…)

| manufacturer | AutoScout24 2025 | Germany 2023 | combined |
|---|---|---|---|
| BMW | 36,526 | 19,471 | 55,997 |
| Mercedes-Benz | 15,066 | 26,402 | 41,468 |
| Audi | 13,692 | 20,625 | 34,317 |
| Volkswagen | 349 | 32,432 | 32,781 |
| Porsche | 24,137 | 3,849 | 27,986 |
| Opel | 59 | 19,415 | 19,474 |
| Ford | 301 | 17,789 | 18,090 |
| Skoda | 0 | 13,174 | 13,174 |
| Seat | 0 | 11,074 | 11,074 |
| Alfa Romeo | 6,993 | 1,333 | 8,326 |
| Renault | 58 | 7,953 | 8,011 |
| Volvo | 3,533 | 4,046 | 7,579 |
| Hyundai | 601 | 6,641 | 7,242 |
| Toyota | 0 | 6,990 | 6,990 |
| Peugeot | 0 | 5,476 | 5,476 |
| Kia | 20 | 5,290 | 5,310 |
| Suzuki | 4,243 | 0 | 4,243 |
| Fiat | 0 | 4,236 | 4,236 |
| Mini | 0 | 4,207 | 4,207 |
| Mazda | 0 | 4,035 | 4,035 |
| Citroen | 0 | 3,538 | 3,538 |
| Nissan | 0 | 3,444 | 3,444 |
| Land Rover | 0 | 2,982 | 2,982 |
| Dacia | 0 | 2,846 | 2,846 |
| smart | 186 | 1,586 | 1,772 |
| Honda | 880 | 753 | 1,633 |
| Jeep | 0 | 1,461 | 1,461 |
| Jaguar | 0 | 1,348 | 1,348 |
| Mitsubishi | 76 | 882 | 958 |
| Maserati | 247 | 668 | 915 |

### Age at listing, before → after

| make | age 0-2 | age 3-5 | age 6-10 | age 11-15 | age 16+ |
|---|---|---|---|---|---|
| Volkswagen | 24 → 4,901 | 58 → 6,175 | 107 → 9,914 | 100 → 7,116 | 60 → 4,675 |
| Mercedes-Benz | 15,065 → 17,576 | 0 → 5,356 | 1 → 8,370 | 0 → 4,982 | 0 → 5,184 |
| Audi | 6,475 → 9,323 | 7,068 → 12,280 | 76 → 7,141 | 53 → 3,678 | 20 → 1,895 |
| BMW | 2,682 → 4,637 | 15,544 → 19,404 | 13,986 → 20,213 | 2,164 → 6,514 | 2,150 → 5,229 |
| Opel | 13 → 3,635 | 12 → 5,707 | 17 → 5,283 | 9 → 2,620 | 8 → 2,229 |
| Ford | 27 → 3,316 | 56 → 5,736 | 115 → 5,784 | 66 → 2,069 | 37 → 1,185 |
| Skoda | 0 → 3,788 | 0 → 5,323 | 0 → 3,113 | 0 → 860 | 0 → 90 |
| Toyota | 0 → 3,339 | 0 → 1,908 | 0 → 976 | 0 → 522 | 0 → 245 |
| Renault | 5 → 2,219 | 13 → 2,276 | 28 → 2,171 | 8 → 857 | 4 → 488 |
| Dacia | 0 → 825 | 0 → 1,209 | 0 → 629 | 0 → 183 | 0 → 0 |

## 5. Price level: 2023 vs 2025 market

Same make, model line, version tier, age at listing and 20k-km band; cells with at least 5 listings on both sides.

| | |
|---|---|
| comparable cells | 993 |
| listings in them (2023 / 2025) | 16,304 / 35,923 |
| 2023 price relative to 2025 (weighted median) | -0.1% |
| middle 50% of cells | -8.3% to +8.3% |

| age | cells | 2023 vs 2025 |
|---|---|---|
| 1-2 | 98 | +2.3% |
| 3-5 | 372 | -0.6% |
| 6-10 | 441 | -0.3% |
| 11-15 | 82 | +1.1% |

If the two markets differ, a model trained on both needs to know when a listing was made (`listing_year`), and age has to be measured at the listing date, not today.

## 6. Still unlinked (top 25)

Mostly commercial vans, which the catalog source doesn't cover, and the VW California camper (left out on purpose).

| make / line | listings |
|---|---|
| Ford Transit | 622 |
| Opel Vivaro | 359 |
| Toyota Proace | 327 |
| Volkswagen T6.1 California | 305 |
| Volkswagen Crafter | 274 |
| Renault Trafic | 268 |
| Fiat Ducato | 222 |
| Volkswagen T6 California | 198 |
| Renault Master | 166 |
| Mercedes-Benz unknown | 166 |
| Peugeot Boxer | 164 |
| Citroen Jumper | 157 |
| Opel Movano | 137 |
| Citroen Jumpy | 127 |
| Ford Tourneo Courier | 111 |
| Opel Zafira Life | 108 |
| Nissan Townstar | 101 |
| Peugeot Expert | 90 |
| Citroen Spacetourer | 84 |
| Fiat Talento | 80 |
| Volkswagen T5 California | 74 |
| Ford Grand Tourneo | 71 |
| Ford F-150 | 66 |
| Fiat Fiorino | 60 |
| Nissan Pulsar | 58 |
