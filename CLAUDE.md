# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Car price valuation app: one XGBoost model (EU / AutoScout24) + FastAPI backend + Next.js frontend. Three top-level folders:

- `CARValML/` — training pipeline, dataset, trained models
- `CARValAPI/` — FastAPI service; `app/services/predictor.py` loads the model named by `ACTIVE_CONFIG` (currently **`eu_v6`** → `CARValML/models/model_eu_v6.pkl` + `model_eu_v6.ranges.json`, the range calibration, which also holds the market year the API prices in; GPU-trained, switched to CPU for serving; the request carries `model` = model line plus optional `variant`/`variant_tier`, and `_identity()` rebuilds line, tier, and the old model_family via `data/processed/line_variant_family.json`; old-style requests like model="RS5" still work through the taxonomy rules) (imports `CARValML/src` via sys.path), reconstructs the full EU feature row at request time (NaN for unknowns → pipeline imputers), and serves `/predict` in EUR
- `carvalfrontend/` — Next.js app; `components/CarForm.tsx` runs Manufacturer (all 81 catalog brands; a note appears for brands without market data) → **Model** (`ModelPicker`, mobile.de style: each model line is a row with its versions as chips, e.g. A5 · S5 · RS 5, plus search and popular models; one click sets line + variant + tier) → year (every year the version was built) → mileage → spec. **Engines are filtered by the chosen year from the catalog** (a 2012 RS 5 only offers the 4.2 V8), and picking one fills in the fuel type. Dropdown data is one JSON per brand in `public/lookup/` (`index.json` + `<slug>.json`), loaded on demand by `lib/lookup.ts`. The form calls the API via `NEXT_PUBLIC_API_URL` (`.env.local`)
- `CARValCNN/` — make/model photo classifier (not yet wired into the API). `src/` holds the original training scripts (still hardcoded to the old `Desktop/nn` / Docker `/workspace` paths). `models/best_model_b3_local.keras` is the best checkpoint as a full model (73 softmax outputs, best val acc 69.6% at epoch 29 of 37; `outputs/training_history.json`); `model_b3_local_weights.weights.h5` holds the last-epoch weights. `models/classes.json` is the output-index → class-name list, reconstructed as the sorted training folder names (Keras `flow_from_directory` order). Model files are gitignored; the originals are in `~/Downloads/nn.zip`. Training images (73 classes, 7,276 imgs) live in WSL `~/nn_data/train`.

**Git:** the repo is on GitHub (private): https://github.com/ediandrei2004/carval, branch `main`. The user is new to git, so Claude runs the git commands: commit + push after each finished piece of work, with clear messages. `.gitignore` excludes `.venv`, `*.pkl`/`*.h5`/`*.keras`, `CARValML/data/raw/`, and `_trash/`.

`_trash/` at the root holds files quarantined during the July 2026 debloat and the US-pipeline cut (old models, VIN experiment, the whole US pipeline incl. cars_raw.csv), structure preserved. Restore by moving back; the user deletes the folder once confident. Don't add to the codebase from there.

## Thesis (drives priorities as of 2026-10-07)

CARVal is the user's **bachelor's thesis**: app finished by ~February 2027, paper written after, due mid-June 2027. The supervisor wants the method choices justified:

- **Price estimation → classic ML (XGBoost).** Tabular data, where trees match or beat NNs and are easier to explain. A fully connected NN stays only as a comparison baseline (MAE/RMSE/R²).
- **Image recognition → CNN**, because classic ML does poorly on fine-grained images.

**Core features (build first):**
1. Price estimate with a range, not a single number (**done 2026-10-16**: eu_v5, calibrated quantile regression; see "Price ranges")
2. Photo upload → CNN top-3 make/model → user confirms → form auto-fills
3. SHAP explanation of what drove the price (**done 2026-10-16**: `src/explain.py`, see "SHAP explanations")
4. Deal check: user enters an asking price → under / fair / overpriced (**done 2026-10-16**: suspiciously low < q10 · good deal < q25 · fair ≤ q75 · overpriced ≤ q90 · far above market, all on calibrated bands)

**Extras (later):** 5. Depreciation curve (already built, see Status) · 6. Similar cars from the dataset · 7. Romanian market data (Autovit/OLX) · 8. Retraining pipeline + model registry + Docker deployment · 9. Maybe: damage detection, multi-photo identification, LLM summary.

**Pieces outside this repo:**
- **NN comparison baseline**: `../CARValUni/` (scripts/train_keras.py, compare_models.py, predict.py; models/carval_keras.keras, preprocessor.json). Old **US/Kaggle data ($)**; there the Keras NN slightly *beat* XGBoost v4 (MAE $3,039 vs $3,176). **Decision: redo the comparison on EU data** (same split, same preprocessor). The old 13,231-vs-616 feature bug looks fixed (preprocessor.json now yields 616, matching the model input), but `predict.py` pairs a `.keras` file from an earlier run with a newer `preprocessor.json`.
- **CNN make/model classifier**: now in `CARValCNN/` (see Project). EfficientNetB3, transfer learning, 300px, 73 classes (Stanford Cars ≤2012 merged, plus newer classes such as Audi Q8, BMW i3, and Porsche Macan from a source still to be documented). Trained in the WSL2 Docker container `nvcr.io/nvidia/tensorflow:25.02-tf2-py3` (mounts `Desktop/nn:/workspace` and `~/nn_data:/nn_data`). Script flaws to fix on the next retrain: val split is augmented, `save_weights` stores the last epoch rather than the best, no held-out test set, and no `classes.json` export.
- **CNN ↔ price data mapping is deferred** (both datasets are still changing). Current overlap: ~27 classes map well, ~11 are thin, and 35 have no listings. Build the integration class-agnostic: a `classes.json` plus a `cnn_class_map.json` data file, never hard-coded.

**Audit findings that shape the work:**
- **Train/serve skew:** the API sends NaN (→ median/most-frequent) for 16 of 22 numeric features plus body_type/country_code, while validation MAE is measured on fully populated rows. Real app accuracy needs its own "as-served" evaluation.
- Dataset: only 25 makes, premium-heavy (BMW, Porsche, Mercedes, Audi, Alfa, Suzuki ≈ 94%). The user plans to extend it.
- Dependencies: one pinned `CARValML/requirements.txt` for both ML and API (the broken UTF-16 `CARValAPI/req.txt` was removed). The venv is Python 3.13.7 with no TensorFlow; check TF support before adding CNN inference.

**Plan (approved 2026-10-07; full version in `~/.claude/plans/sparkling-hatching-twilight.md`):**
- Phase 0, Oct 7–18: git init, clean requirements, fixed train/val/test split + eval protocol (MAE/RMSE/R²/MAPE + segments), as-served eval.
- Phase 1, Oct 19–Nov 8: quantile XGBoost (q10/q50/q90) → real range + deal check.
- Phase 2, Nov 9–29: SHAP via XGBoost `pred_contribs`, aggregated to source features.
- Phase 3, Nov 30–Dec 20: `POST /identify` photo → top-3 → confirm → prefill.
- Phase 4, Jan 4–24: EU NN baseline + Ridge vs. XGBoost comparison table.
- Phase 5, Jan 25–Feb 28: similar cars, Docker, retraining pipeline. Romanian data needs a source decision by December.

## Product vision (pre-thesis; thesis features take priority)

An enthusiast destination, not just a one-shot valuation tool. Explicitly NOT a live-auction marketplace (no Cars & Bids clone), so no features that are empty without outside users. Three "rooms":

1. **The Cockpit** (built): valuation as a configurator-style experience. Full-bleed dark "ops room" design (3 colors: #0b0c0e / #ecebe7 / #ff4a1f accent, DIN-style type, sharp corners, odometer price roll) with live what-if sliders that re-query the model. Approved design prototype: https://claude.ai/code/artifact/faf46b39-b473-4c64-9ddb-53f3b9882f2e
2. **The Showroom**: browse the 108k AutoScout24 listings with the model's fair-price verdict on each, plus editorial cuts ("depreciation disasters", "best €/hp"). Framed as market records (Nov 2025 snapshot). Overlaps with thesis features 4 (deal check) and 6 (similar cars).
3. **Listing Studio**: a vision LLM writes a listing from photos, and our model stamps the price. Overlaps with extra 9 (LLM summary). Build last, if ever.

**Status:** EU migration completed 2026-07-09. Cockpit frontend rebuild completed same day — all pages use the ops-room design system (tokens + widget classes in `globals.css`, Barlow/Barlow Condensed via next/font, shared `Topbar`), the result page is a live cockpit (`Odometer`, `DepreciationCurve` canvas, debounced what-if slider with curve interpolation for instant feedback), and the API gained `POST /predict/curve` (batch mileage sweep, one model call). `/find-car` was replaced by a `/showroom` placeholder (Showroom now deprioritized in favor of the thesis plan above). The old generation lookup (`data/processed/generation_lookup.json`) numbers generations wrongly (a 2019 A4 as "gen 2"); since eu_v4 it's superseded by `generations.csv`.

**Where we are (2026-10-16):** Phase 0 is done (git + GitHub, evaluation protocol, as-served evaluation, data audit, taxonomy, catalog for 81 brands, segments, German generations), and the form was reworked (all brands, mobile.de-style model picker with versions, year-aware engines). **Phase 1 is done, ahead of schedule:** eu_v5 is live with calibrated price ranges that widen where data is thin, plus the deal check on the result page. **Phase 2 (SHAP) is done the same day:** a per-car driver chart on the result page plus a global importance report and figure for the thesis. Core features 1, 3, and 4 are done; left are #2 (photo → make/model, CNN as a secondary module) and the thesis comparison (NN baseline, Phase 4). The user owes the professor a features document (still has ideas to feasibility-check first). The user takes it step by step and reviews the app by clicking through it.

**2026-10-17:** the professor approved the approach and wants the car database (catalog) described in the thesis and the defense. Work moved to **adding priced datasets (Europe only; the user ruled out the UK)**, linked automatically to the catalog. First one: Germany 2023 (see "Second dataset").

**2026-10-18: eu_v6 is live** (AutoScout24 2025 + Germany 2023, 345,804 listings; see "Multi-source training (eu_v6)"). The form now has market data for 52 of 81 brands (was 23).

Next, the user's priority is the German brands (BMW/Mercedes/Audi/Porsche/VW/Opel), in one shared model: old cars first (worn vs collectible), then VW-group generations. Side finding: without a country field, both models price NL/AT cars 6-8% too low.

**Known issues from the user's click-test (2026-10-18), for later:**
- **Price vs mileage isn't monotone for thin cars.** A 2012 RS 5 is priced lower at 90k km than at 200k km, and barely above 300k km. Planned fix: XGBoost `monotone_constraints` (price non-increasing in mileage; mind `km_per_year` = mileage/age, which carries mileage too). Normal cars (e.g. a Passat) curve fine.
- **The engine list needs its own cleanup project** (user, 2026-10-22: "really complicated for no good reason and it kinda breaks things"). Known problems in `catalog/engines.csv` → `build_eu_ui_lookup._engine_options`:
  - The RS 5's 2.9 V6 shows as a 3.0.
  - A fake "1.6L diesel 170 HP" Passat exists.
  - Engines merged by label get availability spans that are too long: early-8T A5 engines show up in 2016.
  - There are too many near-duplicate options per version.

  Since 2026-10-22 each engine also carries `gens` (the real generations it was offered in), so the list follows the generation chips.
- **The user's old Passat is valued ~€7k vs ~€4k in real life** (eu_v5 said €10k+). Part may be the market: the model learned western-EU dealer asking prices, not Romanian or private-sale prices. Part is the old/high-mileage everyday-car problem.
- `/predict` takes ~0.6 s with eu_v6 (3000 trees × depth 10; mostly the TreeSHAP drivers). Fine for now; speed up later (e.g. SHAP only on request, or approximate contributions).
- **Use `npm run build` + `next start` to run the frontend.** `next dev` started from Claude's background shell hit a Turbopack panic loop ("Next.js package not found", likely Windows path casing) that reloaded the page endlessly.

## Commands

**Run ML commands from `CARValML/`, using the project venv** (it also has fastapi/uvicorn for the API).

```powershell
cd CARValML
.venv\Scripts\python.exe -m src.train_eu [eu_v6|eu_v5|...]  # train (default eu_v6, ~2.3 h on GPU; eu_v5 ~13 min): val report, range calibration, refit train+val, test score (per source)
.venv\Scripts\python.exe -m src.experiment_sources            # does a second dataset help? 6 variants on val (~15 min on GPU) -> reports/sources_experiment.md
.venv\Scripts\python.exe -m src.compare_eu_v6                 # eu_v5 vs eu_v6 on the same test cars + breakdowns (~2 min) -> reports/eu_v6_comparison.md
.venv\Scripts\python.exe -m src.experiment_learning_curve     # eu_v6 on 10-100% of the data, by comparables (~16 min on GPU; --report-only redraws) -> reports/learning_curve.md + figure
# reports/thesis_findings.md collects thesis-worthy results (numbers + source report); add to it when an experiment produces one
.venv\Scripts\python.exe -m src.experiment_ranges             # range experiment (~7.5 min on GPU) -> reports/ranges_experiment.md
.venv\Scripts\python.exe -m src.explain                       # global SHAP importance -> reports/shap_global.md + reports/figures/shap_global.png
.venv\Scripts\python.exe -m src.experiment_missing            # step-2 experiment -> reports/step2_missing_values.md
.venv\Scripts\python.exe -m src.audit_data                    # data audit measurements (~40s) -> reports/data_audit_measured.json; findings in reports/data_audit.md
.venv\Scripts\python.exe -m src.experiment_taxonomy           # taxonomy value test -> reports/taxonomy_experiment.md
.venv\Scripts\python.exe -m src.catalog                       # car catalog -> data/reference/catalog/*.csv (downloads source once)
.venv\Scripts\python.exe -m src.segments                      # draft segments for every catalog line from dimensions (after src.catalog)
.venv\Scripts\python.exe -m src.check_generations           # draft generations vs catalog phases -> reports/generation_check.csv
.venv\Scripts\python.exe -m src.experiment_generations      # old vs new generation features -> reports/generation_experiment.md
.venv\Scripts\python.exe -m src.evaluate_all                  # every version side by side + breakdowns + unseen-model test (~2 min) -> reports/full_evaluation.md
.venv\Scripts\python.exe -m src.evaluate_eu                   # baseline eval (~20s) -> reports/baseline_eval.{md,json}
.venv\Scripts\python.exe -m src.report_de2023                 # Germany 2023 dataset: cleaning, catalog link rates, engine-match check, coverage, 2023-vs-2025 prices (~40s) -> reports/dataset_de2023.md
.venv\Scripts\python.exe scripts\build_eu_ui_lookup.py [eu_v6] # pass the config the API serves (its training listings = "market data") -> writes carvalfrontend/public/lookup/*.json directly (catalog-driven, per brand)
#                                                               + data/processed/line_variant_family.json (the API needs it). Rerun after catalog/taxonomy changes.

# API (from CARValAPI/, same venv):
cd ..\CARValAPI
..\CARValML\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Frontend: npm run dev in carvalfrontend/ (expects API on 127.0.0.1:8000, see .env.local)
```

There are no tests. The frontend has ESLint (`npx eslint components app lib`) and a type check (`npx tsc --noEmit`); `npm run build` must pass. After a rebuild, restart `next start` (a stale server on port 3000 keeps serving the old build).

## Architecture

**Config-driven training.** `src/config.py` holds the `TrainingConfig` dataclass, `EU_CONFIG` (`eu_v1`, all 32 listing features), `EU_V2_CONFIG` (`eu_v2`, only the 15 `FORM_FEATURES`), `EU_V3_CONFIG` (`eu_v3` = eu_v2 + `native_missing` + `field_dropout=0.75`), `EU_V4_CONFIG` (`eu_v4` = eu_v3 + taxonomy + real generations), and `EU_V5_CONFIG` (`eu_v5` = eu_v4 with `quantiles=[0.1, 0.25, 0.5, 0.75, 0.9]`; **the live model** since 2026-10-16): feature lists, XGBoost hyperparameters, `version_tag`. The loader `src/data_loading_eu.py` produces every engineered column (year from registration_date, engine_liters from cc, equipment-list counts, car_age, km_per_year), so the model pipeline is just `ColumnTransformer → XGBRegressor`. With `native_missing` (eu_v3) numeric features pass through with NaN intact (XGBoost routes missing values) and blank categoricals become `"unknown"`, the same token the loader uses for missing descriptive values. Older configs impute median/most-frequent, which turned a blank drivetrain into "4WD". `field_dropout` adds a training-only copy with optional form-field groups blanked (`evaluation.field_dropout`). The whole thing is wrapped in `TransformedTargetRegressor` with `log1p`/`expm1` (models predict log-price internally). Prices are EUR; price cap 500k because the dataset is premium-heavy.

**Evaluation protocol** (`src/evaluation.py`, used by every model incl. future NN/baselines): a 70/15/15 train/val/test split assigned by md5 of the listing `id`, which stays stable when the dataset grows. Metrics are MAE/RMSE/R²/MAPE/MdAPE/within ±10%/±20%, plus segment tables (price band, make, age, generation known). **Tune on val, report on test.** `mask_to_form` reproduces what the API sends (`FORM_FEATURES` in `config.py` must mirror `_build_row`).

**Model versions** (test MAE, full form / minimal form): eu_v1 as served 8,384 / 18,044 · eu_v2 5,869 / 14,887 · eu_v3 5,989 / 8,899 · eu_v4 5,514 / 6,766 · **eu_v5 (live since 2026-10-16, GPU-trained)** 5,358 / 6,680 (eu_v3 + taxonomy + real generations, via `load_eu_enriched()`; `IDENTITY_FEATURES` in config count as known in the minimal form, because the planned form asks make → line → variant). eu_v4 was best or tied in nearly every breakdown and went live with the form's variant step; eu_v5 (its median) is better again. eu_v1–v4 numbers come from CPU training, eu_v5's from the GPU, so a small part of the difference is device noise. Unseen-model test (leave one model line out, 25 lines): median MdAPE 16.6% for both v3 and v4. v4 wins when a car fits its class (i3, V40, X6, A5) and loses when it doesn't (Q8 e-tron prices like an ICE big SUV, Citan like a V-Class, i10, XM). Next levers: a new-price estimate per variant, splitting VAN into small/large, EV-specific depreciation.

**Price ranges** (`src/ranges.py`, 2026-10-16; experiment in `reports/ranges_experiment.md`). eu_v5 is one XGBoost model with `objective="reg:quantileerror"` predicting q10/q25/q50/q75/q90 of the log price. q50 is the price, and it's slightly more accurate than eu_v4's point model. Two bands are calibrated with conformalized quantile regression (CQR, Romano et al. 2019): 80% (q10–q90) and 50% (q25–q75). The score is max(log lo − log y, log y − log hi); the widening Q is the ceil((n+1)·target)/n quantile of the scores, applied as lo·e^−Q, hi·e^Q. Calibration is per **support bucket** × form completeness (engine given or not). Support = training listings of the same make, model line, and variant tier within ±2 model years. Buckets: 200+ · 50-199 · 10-49 · 1-9 · 0 · unseen line · unseen brand. The unseen widenings come from leave-one-line-out (25 lines) and leave-one-brand-out (Volvo, Suzuki, Honda, Hyundai, Maserati, Rolls-Royce, Ford) fits. Bucket "0" counts as an unseen line, and thinner support never gets a narrower band (`enforce_monotone`; without that, bucket "0" covered only 52%). Calibration uses the train-only model on val; the served model is refit on train+val, and test coverage is checked with it: 80% band 80.6%, 50% band 51.3%. Median 80% widths: ~±15% at 200+, ~±24% at 10-49, ~±31% at 1-9, ~±42% unseen (wider in the minimal form). `model_eu_v5.ranges.json` holds the Q table and the train+val support table (the API computes the bucket per request). `train_eu.py` handles range configs automatically (`config.quantiles`). Deal verdicts: `ranges.deal_verdict`.

**SHAP explanations** (`src/explain.py`, 2026-10-16). `Explainer` uses XGBoost's exact TreeSHAP (`pred_contribs=True`) on the price output (the median quantile for eu_v5): bias + contributions = the log price, to within ~3e-5. The 944 model columns are summed into readable factors (`GROUPS`: Model, Version, Generation, Age, Mileage, Engine, Gearbox, Drivetrain, Fuel, Colours). Euro effects split (price − baseline) in proportion to the log contributions, so baseline + all drivers = the price exactly. The baseline (~€38k) is the model's price for the average listing. The API returns `baseline_price` + `drivers` [{factor, detail, effect_eur, effect_pct}] (~5 ms per car). When the generation is unknown, its contribution is folded into Model, because there it marks non-German brands rather than missing info. The frontend `PriceDrivers` component draws diverging bars (up = accent, down = grey; the top 6 plus "Other factors"). Global importance on test (full form): Mileage 23.6%, Model 22.0%, Engine 17.6%, Age 14.8%, Generation 12.2%, Version 6.6%, the rest <1.5% each.

**Model registry.** Training writes `models/model_<version_tag>.pkl` and updates `models/model_registry.json`. Entries for deleted old versions (US v1–v4) were kept as metrics history; their .pkl files are in `_trash/`.

**Prediction path (API).** The predictor builds a one-row DataFrame with all EU columns (then selects the active config's features): identity from `_identity()` (model line, variant tier, model_family), brand tier and segment from the reference CSVs, generation from `assign_generations` (preloaded table), engineered values computed at request time (car_age, km_per_year), hp/liters regex-parsed from the engine label the form sends (e.g. "4.2L V8 petrol · 450 HP", from the catalog via the lookup builder), and NaN for everything the user can't know. eu_v4 uses native missing handling: numeric NaN goes to XGBoost as is, and blank text becomes "unknown". `/predict/curve` builds the identity once and only varies the mileage.

**Car taxonomy** (`src/taxonomy.py`, live in eu_v4): `apply_taxonomy(df)` adds `brand_tier` (1 budget to 6 luxury-exotic, from `data/reference/brand_tiers.csv`), `model_line` (A5/S5/RS5 → "A5"; X5/X5 M → "X5"; 911/991/992… → "911"), `segment` (A–F, SUV-B…SUV-F, MPV, VAN, PICKUP, SPORTS, GT, SUPER, from `data/reference/model_lines.csv`), and `variant_tier` (0 base, 1 sport, 2 performance, 3 halo; badge rules per brand, read from model name + `model_version`). **Cosmetic packages and trim lines (S line, AMG Line, M Sport, R-Line, N Line, Veloce) are deliberately not tiers.** The user's distinction: they're options, while S5/RS5/M4/Quadrifoglio are different cars. Both CSVs are meant for the user to review and edit; `reports/taxonomy_review.csv` lists every line × tier with median hp and price. Measured on val (eu_v3 + all taxonomy): full form −7%, minimal form −24%, rare models −4%. The form asks for the variant through the model picker's version chips.

**Car catalog** (`src/catalog.py`, built 2026-10-12): what each car *is*, independent of price data, so listings can be linked to a description of the car (the user's idea: a model with one A8 listing should still know it's a big premium limo like the 7 Series and S-Class, with known generations and engines). Source: gor3a/vehicle-makes-models v1.0.2 (**ODbL 1.0**, compiled from autoevolution.com; attribution required, and a published derived catalog must stay ODbL). Raw sqlite in `data/raw/vehicle-makes-models/` (gitignored). Scope: `data/reference/eu_makes.csv` (80 EU-sold brands, editable), models/phases active 1990+, **nothing starting in 2026** (user rule: no price baseline yet). Output in `data/reference/catalog/`: `lines.csv` (make, model_line, years, segment if known), `phases.csv` (dated facelift phases; the source's "generations" are really facelift phases), `engines.csv` (hp from the label when the source field disagrees; per engine a readable `variant` name and `variant_level`: A5 / S5 / RS 5, 3 Series / M340i / M3 / M3 CS, C-Class / C 43 AMG / C 63 AMG, 911 Carrera S / GTS / Turbo S / GT3 RS. The variant identity lives in the source *model* entry or the separate Mercedes-AMG make, never in the engine label, so it's carried through explicitly; Mercedes AMG level comes from the engine's badge number, cylinders, or hp; BMW M Performance from an M+2-3 digit code in the label), `source_model_map.csv` (every source name → model line, for review). Name cleanup folds body styles (Variant, T-Modell, 3/5 Doors…) and performance models (M3, RS Q8, 911 Turbo S, Golf R) into their lines via the taxonomy rules (link rates to the listings: see the Segments paragraph). The catalog still includes some non-EU models of EU brands (e.g. VW Atlas, Toyota Tundra), which is harmless. New brands' tiers in `brand_tiers.csv` are marked DRAFT for review.

**Segments for every catalog line** (`src/segments.py`, 2026-10-13): `model_lines.csv` now covers all 81 brands (1,630 lines). Columns are `segment_source` (`manual` = hand-set, never overwritten; `auto` = drafted) and `confidence`. Auto rules, in order: name keywords (pickups, vans, MPVs) → hypercar brands → low cars (era-adjusted height: ≤1.24 m + 400 hp = SUPER, ≥4.55 m = GT, else SPORTS) → SUVs (≥1.50 m tall, height/length ≥ 0.325, ≥ 4 m long) → A–F by era-adjusted length (+12 mm per year before 2018; mainstream brands capped: below 4.72 m → C, below 5.05 m → D). Agreement with the original hand-set rows: 92% exact-or-neighbouring class. Tall budget cars and hatchbacks (Dacia Logan/Sandero, ZOE, 307, Leaf, Jazz…) were corrected by hand as manual rows. Low-confidence auto rows are listed in `reports/segment_review.csv`. Catalog fixes made for this: make prefixes stripped (SKODA, CITROEN), regional aliases resolved to the European name (`_ALIAS_EU`: "Jazz / Fit" → Jazz, "Escudo / Grand Vitara" → Grand Vitara), trims/bodies folded (Combi, Scout, FR, SC…), dimensions + weight exported per engine. `data/reference/catalog_additions.csv` hand-adds models and phases the source lacks (A6 e-tron, Sprinter, BYD Seal/Seal U/Tang, smart #1/#3, Z4 G29, older Vito/Citan…). Listings → catalog: 99.8% linked to a line, 99.3% to a dated phase.

**Generations** (`data/reference/generations.csv` + `src/generations.py`, 2026-10-12): hand-drafted real generations (chassis code, years, facelift year, notes) for BMW, Mercedes, Audi, and Porsche (84% of listings), replacing the old lookup's wrong numbering (a 2019 A4 is now "A4 B9", not "gen 2"). `src/check_generations.py` cross-checks them against the catalog's phases: 210 confirmed, and every disagreement was explained (catalog gaps or mid-generation variant launches), so the user didn't have to review rows. `assign_generations(df)` adds gen_code, gen_index, gen_start, design_age, facelift (overlapping generations go to the newer one; electric listings prefer an "electric" generation, e.g. Macan EV; ±1-year registration grace). Measured: about the same accuracy as the old lookup (val MAE 5,593 → 5,572), because trees already infer generation from line + year when data is plentiful. Generations matter for rare models, cross-dataset linking, and explanations. Live in eu_v4 and named in the API's explanations ("A5 F5, after its facelift"). Known limit: in a changeover year the newer generation is assumed (a 2019 911 GT3 RS is labelled 992, though it was the last 991.2). Biggest remaining error: old cars (BMW 16+ years: 23% MdAPE vs ~8.5% for newer), where worn cars and collectible ones (E46 M3, E39 M5) get mixed up. The user is unconvinced by a fixed "collectible" flag (an E46 and a McLaren F1 are both collectibles); still open. **Other brands' generations are parked (user decision 2026-10-14):** an automatic attempt failed (engine overlap and length change between catalog phases don't separate facelifts from new generations), hand-drafting them is too much work for too little gain (<1% measured), and those brands are ~16% of listings. Revisit when new data (e.g. Romanian) makes them matter. Those cars get generation "unknown", which the model handles.

**Second dataset: Germany 2023** (2026-10-17; `src/data_loading_de2023.py`, `src/catalog_link.py`, report `reports/dataset_de2023.md`). Kaggle "Germany Used Cars Dataset 2023" (user wspirat, **CC0** public domain; cite it anyway), 251k AutoScout24 Germany listings, raw file in `data/raw/germany_2023/data.csv` (gitignored). The adapter maps it to `load_eu_data`'s columns, tags `source="de2023"`, `listing_year=2023`, `country_code="DE"`, and measures `car_age` **at the listing date** (the AutoScout24 loader still uses today's year; aligning both belongs to the eu_v6 step, along with the API's reference year). Missing in this source: engine size, body type, interior colour, equipment, owners; drivetrain is 4WD only when the description names quattro/xDrive/4MATIC/etc. 237,853 rows after cleaning. **Catalog link** (`catalog_link.py`, usable for any dataset): `resolve_lines` renames listing lines to catalog spellings (exact → spacing/punctuation-insensitive → `catalog.map_model` → hand aliases in `data/reference/listing_aliases.csv`, regex on the listing model name, first match wins: Grandland X → Grandland, ML → M-Class, Mini Cooper/One → Hatch, T6 Multivan → Multivan…), because the form sends catalog names. `link_listings` adds line/phase links and an **engine match**: same line, phase year ±1, power ±3% (min ±3 hp), same fuel family (petrol incl. hybrid/LPG/CNG, diesel, electric). It fills `cat_liters` only when every match has the same displacement. Checked on AutoScout24 (true size known): 74% matched, **97.2% correct within 0.1 L**. Germany 2023: line 97.6%, phase 96.2%, engine 70.5%; the rest is mostly commercial vans the catalog source lacks, plus the VW California camper (deliberately unlinked). Coverage: 29 brands with no listings before (Skoda 13k, Seat 11k, Toyota 7k, Peugeot, Fiat, Mini, Mazda, Dacia…), VW 349 → 32.8k, Mercedes older than 2 years 1 → 23.9k. **Same car, same age at listing: 2023 prices ≈ 2025 prices (−0.1%; middle half of cells ±8%)**, so mixing the two markets is fine once age is measured at the listing date. The catalog was fixed along the way: hand-added lines were missing from `lines.csv` (inner merge), Tesla "Model S" was "Model", Suzuki "Wagon R+" was "R", smart "#1" was "1", every Tucson was "ix35" (now ix35 only 2009-2015), and case-only duplicates (ATTO 2/Atto 2, SCENIC/Scenic) merge. `taxonomy.segment_lookup()` ignores capitalisation and lets hand-set segments win.

**Multi-source training (eu_v6, live since 2026-10-18).** `src/data_sources.py` stacks the sources:
- age counted at the listing date (AutoScout24 2025, Germany 2023)
- `listing_year` as a feature
- catalog line spellings via `LineResolver`, which the API shares
- missing engine sizes filled from the catalog

eu_v6 = eu_v5 + `listing_year`, both sources, **3000 trees, depth 10**. Why the bigger model (`src.experiment_sources`, val, AutoScout24 val cars, full form):
- With eu_v5's 600 trees / depth 8, the second dataset cost 6% (5,888 vs 5,528).
- The AutoScout24-only bigger model scores 5,281, and both sources at 3000/10 score 5,292 (a tie). So the gain on old cars comes from capacity, not from the German data.
- On the German val cars, both sources score 2,948 vs 5,892, plus the 29 new brands.
- Weighting the German rows at 0.5 didn't help.

**Test** (`reports/eu_v6_comparison.md`, same 16,158 AutoScout24 cars): eu_v6 5,148 / 6,526 vs eu_v5 5,358 / 6,680. Better in every breakdown:
- premium four −3.6%
- brands with <1,000 listings before −10.9%
- every age and price band

Germany 2023 test: 2,892 (MdAPE 7.8%); brands absent from AutoScout24: MdAPE 6.6%. 80% band coverage 80.1%. SHAP has a "Market" factor (`listing_year`). One training run takes ~2.3 h on the GPU (34 fits).

**Car-generation detection, legacy** (`src/generation_detection.py`): normalizes make/model into `model_family` (per-make heuristics for Audi/BMW/Mercedes naming), then assigns the old `generation_id` by year via `data/processed/generation_lookup.json`. eu_v4 still uses `model_family` as a feature but not the old generation_id/model_gen; real generations come from `src/generations.py`.

## Working style

- The user is newer to Python/ML tooling: state assumptions explicitly before nontrivial changes, and if a request has multiple reasonable interpretations, present them instead of picking one silently. Suggest the simpler approach when one exists.
- There is no test suite. Verification means actually running the affected piece — train script metrics, an API request via Invoke-RestMethod, the frontend page compiling — not just that the code imports.

## Gotchas

- **Age and time.** eu_v1–v5 compute `car_age` from `datetime.now().year` at training time (the old loader still does). eu_v6+ (`src/data_sources.py`) count age at the listing date, so each dataset keeps its own age. The API prices in the newest market year (`market_year` in the ranges JSON) with the car's age as of today, so a car's estimate drops as it ages. Never count ages from today across datasets collected in different years: the same 2019 car would get one age and two prices about 20% apart.
- The frontend's fuel options must match the dataset's `fuel_category` values exactly (`Gasoline`, `Diesel`, `Electric/Gasoline`, `Electric`, `Electric/Diesel`, `LPG`) — "Hybrid" or "Petrol" would one-hot to all-zeros and silently degrade the estimate.
- Data limits (see `reports/data_audit.md`): `had_accident` is unusable (3 True of 118k), condition fields are mostly "not stated", generations exist only for BMW/Mercedes/Audi/Porsche, and Audi families "RS", "e-tron", and "A6" wrongly merge different cars. Equipment lists are clean (149 standardized items). Prices are asking prices from 7 western-EU countries, and country matters (−8% MAE when known).
- **Python string escapes in patch scripts:** writing `\b` inside a non-raw heredoc string once produced invisible backspace characters in regexes (catalog.py, 2026-10-13). Edit regex code with the Edit tool, or scan for control characters afterwards.
- Trained `.pkl` files in `models/` and the raw data in `data/raw/` are large generated artifacts: regenerate rather than edit. Both are gitignored, so a fresh clone needs `python -m src.train_eu` and the AutoScout24 CSV.
- **Training runs on the GPU** (`config.DEVICE`: `cuda` when `nvidia-smi` exists; override with `CARVAL_DEVICE=cpu`). It's an RTX 5060 Ti, 3.6x faster than the CPU, and the user wants heavy work there. The very first CUDA run on this new card compiles kernels (~35 s, cached afterwards). CPU and GPU predictions differ slightly (median 1.5%), so report thesis numbers from one device. The API switches the loaded model to CPU. Multi-fit runs (train_eu for eu_v5, experiment_ranges) take 7–13 minutes, so run them in the background and say so.
- The user sometimes has CLAUDE.md open in VS Code; editing it on disk then causes "file is newer" save conflicts on their side. Mention it when editing CLAUDE.md.
