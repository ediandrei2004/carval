# eu_v8 preparation (2026-11-11)

Implements the data fixes from `reports/audit_eu_v7_2026-11-11.md`. Nothing was trained. Every change is
switched on by `EU_V8_CONFIG` (`src/config.py`) and off by default, and `load_frame(CONFIGS["eu_v7"])`
was checked to return the audit's frame unchanged: 345,804 rows, identical ids, splits, tiers, lines,
generations, hp and prices. (`engine_liters` differs on 7,296 rows from the audit's *cached* frame, because
of the engine-spec repair committed after the audit, 078c24d; 20 of those are from this work, see 5d.)

**Train:** `cd CARValML; .venv\Scripts\python.exe -m src.train_eu eu_v8` (same features and model size as eu_v7,
so the comparison measures the data alone). Then `python -m src.compare_models eu_v7 eu_v8`.

## Frame: eu_v7 → eu_v8

| | eu_v7 | eu_v8 |
|---|---|---|
| rows | 345,804 | 339,743 |
| as24 train / val / test | 75,620 / 16,173 / 16,158 | 71,746 / 15,388 / 15,363 |
| de2023 train / val / test | 166,797 / 35,350 / 35,706 | 166,403 / 35,239 / 35,604 |

Removed: 2,389 brand-new ads (to `data/processed/new_prices.csv`) + 3,672 rows by the cleaning rules
(`data/processed/eu_v8_dropped_rows.csv`, one row each with rule, evidence, comparable median):

| rule | all | as24 | de2023 | train / val / test |
|---|---|---|---|---|
| pre-registered (`is_preregistered`) | 2,726 | 2,726 | 0 | 1,940 / 399 / 387 |
| price 4x off comparables | 480 | 75 | 405 | 324 / 79 / 77 |
| old car with no mileage (≤100 km, age ≥3) | 181 | 61 | 120 | 134 / 27 / 20 |
| damaged / parts / export keyword AND price < ½ comparable median | 137 | 100 | 37 | 93 / 21 / 23 |
| price equals mileage | 72 | 36 | 36 | 56 / 8 / 8 |
| new car with used mileage (age 0 > 60k km, age 1 > 100k) | 49 | 41 | 8 | 38 / 6 / 5 |
| registered after the snapshot date (2025-11-08) | 26 | 26 | 0 | 20 / 3 / 3 |
| test ad ("Testinserat") | 1 | 0 | 1 | 0 / 0 / 1 |

## Changes

### 1. Variant tiers — `src/taxonomy.py`
`line_and_variant(..., rules=1|2)`, `apply_taxonomy(df, rules)`; default 1 everywhere (API, catalog builder
unchanged). Rules 2: VW "R" only next to the model / body / engine / gearbox word, camera words
("R-Kamera", "Rückfahrkamera" — which `_norm` turns into "r ckfahrkamera") stripped as noise; "OPC Line"
cosmetic; BMW M Performance with gearbox suffix ("M140iA", "M 235 xDrive", "X5 M 50d"), and an ordinary
engine code under an "X4 M" model ("20d M Sport") = tier 0; Audi S/RS and Mercedes AMG 35-65 read from the
version text (digit must match the line). `demote_implausible_tiers`: tier ≥1 with hp < 0.5 × the median hp
of the same make/line/tier (≥10 claims) → tier 0; if the badge is in the structured model field ("M3",
"RS 5") the power is blanked instead (kept in `engine_hp_raw`). Electric cars exempt (registrations list
continuous power: Taycan 4S at 190 hp). 0.5 chosen from the measured valley (real 930 Turbo / W220 S 55 sit
at 0.55-0.6). Result: 142 demoted (Mini 41, Porsche 23, Opel 17, Audi 14, VW 14, Ford 12), 20 hp blanked
(BMW 17). Tier counts (eu_v8 rows), rules 1 → 2: VW tier 2 903 → 468 (−451, +8 R36 Passats; 6 real Rs with
hp ≥260 still lost: 2 Polo R WRC, "R-Kamera"-only texts); Opel tier 2 376 → 188; BMW 151 up (M140i…),
52 down (" m 21\"" false hits); Audi +74; Mercedes +59. Golf tier medians now 116 / 230 / 300 hp. Example
rows moved each way: `scratchpad/prep/tier_examples.csv` and the p09c log (10 down: T-Cross "Rückfahrkam.",
Caddy, Fiesta "RFK", Insignia "OPC LINE"; 10 up: CLE "53 AMG", M440iA, S4 Avant, RS 6, M850iA).

### 2. Price plausibility — `src/cleaning.py` (new)
Rules in the table above. Comparables = same make, line, tier, year, hp ±7% (≥10 rows), else same without
hp band; the tier is never dropped from the key (keeps the E46 M3 CSL next to M3s; 0 M3s over €80k
dropped). High side exempt for collector cars (age ≥15 and <60k km, or "Youngtimer/Sammler/Unikat/1 of N"):
45 of 293 high-side hits were these (Passat W8 33,500 km, SL 70 AMG, S 600 Pullman). Keywords alone don't
drop (dealers write "we buy Motorschaden cars"; AS24 "accident" words are mostly "non accidentée", ratio
0.98 → not used in descriptions). Check: of the 87 eu_v7 test rows the ratio rule flagged, the live model
disagreed >2x with 72. No out-of-fold step added.

### 3. Split by car — `src/evaluation.py`
`car_groups` (union-find over real VIN and `CAR_KEY` = make/model/version/year/hp/colour/km),
`assign_split_by_car` = `assign_split` of the group's smallest id, computed on all rows before any drop.
5,151 groups / 11,415 rows; 2,550 rows change split; 0 groups straddle. 699 eu_v8 test rows were eu_v7
train/val. `compare_models` now scores on the new config's test set (cleaned, by car), gives each model its
own badge rules and generation table, and adds a slice "test under both splits" (50,268 rows) that neither
model trained on.

### 4. Condition groups — `cleaning.split_unused_stock`
`is_new` (2,389; 12 brands, Mercedes 1,265, median €77k, 10 km) → `new_prices.csv`; `is_preregistered`
(2,726) dropped; demo / rental kept.

### 5. Smaller fixes
a. Registration after snapshot / used mileage on a "new" car / no mileage on an old car: see table.
b. "Porsche kW stored as hp" (audit): wrong — kW is 1.36× consistent (Macan Turbo 197 hp / 145 kW), the whole
   power field is wrong; handled by the tier hp check (Porsche 23 demoted). hp 1-5 (27 rows, "110 kW/150 CV"
   parsed as 1) → NaN (`repair_power`).
c. TT RS 0.5 L: catalog stores 480 cc; `engine_specs` already repaired it but marked it contested → NaN.
   Added: a stored size <0.6 L or >250 hp/L is the typo for sure → label stands (4 catalog rows; 10 TT RS
   and 10 Astra 1.2 listings get 2.5 / 1.2 L). Form output unchanged (it already used the label).
d. de2023 drivetrain: left as "unknown". Catalog inference tested: 91.9% accuracy on 47k AS24 rows with a
   known drive — too low. Blanking drivetrain shifts eu_v7 by −0.26% median (MdAPE 7.05 → 7.13%), so the
   mixed token carries no meaningful bias.
e. `train_eu._unseen_scores`: test rows excluded (unconditional; protocol fix, no effect on predictions).

### 6. Generations
`train_eu` reads `generations.csv` bytes at the start and pins those at the end (was: copy at the end), so
the pinned table is the one the frame used. The live file has the 26 corrections; eu_v8 trains with them.

## Files changed
`src/taxonomy.py`, `src/cleaning.py` (new), `src/config.py` (fields + `EU_V8_CONFIG`), `src/evaluation.py`,
`src/data_sources.py` (`load_frame`), `src/data_loading_eu.py`, `src/data_loading_de2023.py`,
`src/engine_specs.py`, `src/train_eu.py`, `src/compare_models.py`, `scripts/build_eu_ui_lookup.py`,
`scripts/build_home_data.py` (both use `load_frame(cfg)`). Written: `data/processed/new_prices.csv`,
`data/processed/eu_v8_dropped_rows.csv`.

## Not done / untested
- Sanity fit (small CPU fit old vs new frame) and the `train_eu eu_v8` dry run were written
  (`scratchpad/prep/p10_sanity_fit.py`, `p11_dry_run.py`) but not run (time). `load_frame(eu_v8)` itself
  ran three times without error; `train_eu` was not executed past import.
- API checked in-process (imports, 3 predictions OK) with rules default 1. When `ACTIVE_CONFIG` becomes
  eu_v8, `predictor._identity` must pass `rules=_CFG.taxonomy_rules` to `line_and_variant` (one line, not
  done: API edits were out of scope). Rebuild the lookup with `build_eu_ui_lookup.py eu_v8` after training.
- `compare_models` changes not executed (needs model_eu_v8.pkl).
- Risks: the ratio rule still drops some real cheap worn cars (€850 Golf IV at 232k km); demoting Porsche
  rows with wrong hp loses a real badge (23 rows); "GTI TCR" / "ID.5 GTX" are not tiers.
