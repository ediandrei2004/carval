# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Car price valuation app: one XGBoost model (EU / AutoScout24) + FastAPI backend + Next.js frontend. Three top-level folders:

- `CARValML/` — training pipeline, dataset, trained models
- `CARValAPI/` — FastAPI service; `app/services/predictor.py` loads the model named by `ACTIVE_CONFIG` (currently **`eu_v4`** → `CARValML/models/model_eu_v4.pkl`; the request carries `model` = model line plus optional `variant`/`variant_tier`, and `_identity()` rebuilds line, tier, and the old model_family via `data/processed/line_variant_family.json`; old-style requests like model="RS5" still work through the taxonomy rules) (imports `CARValML/src` via sys.path), reconstructs the full EU feature row at request time (NaN for unknowns → pipeline imputers), and serves `/predict` in EUR
- `carvalfrontend/` — Next.js app; `components/CarForm.tsx` runs Manufacturer (all 81 catalog brands; a note appears for brands without market data) → **Model** (`ModelPicker`, mobile.de style: each model line is a row with its versions as chips, e.g. A5 · S5 · RS 5, plus search and popular models; one click sets line + variant + tier) → year (every year the version was built) → mileage → spec. **Engines are filtered by the chosen year from the catalog** (a 2012 RS 5 only offers the 4.2 V8), and picking one fills in the fuel type. Dropdown data is one JSON per brand in `public/lookup/` (`index.json` + `<slug>.json`), loaded on demand by `lib/lookup.ts`. The form calls the API via `NEXT_PUBLIC_API_URL` (`.env.local`)
- `CARValCNN/` — make/model photo classifier (not yet wired into the API). `src/` holds the original training scripts (still hardcoded to the old `Desktop/nn` / Docker `/workspace` paths). `models/best_model_b3_local.keras` is the best checkpoint as a full model (73 softmax outputs, best val acc 69.6% at epoch 29 of 37; `outputs/training_history.json`); `model_b3_local_weights.weights.h5` holds the last-epoch weights. `models/classes.json` is the output-index → class-name list, reconstructed as the sorted training folder names (Keras `flow_from_directory` order). Model files are gitignored; the originals are in `~/Downloads/nn.zip`. Training images (73 classes, 7,276 imgs) live in WSL `~/nn_data/train`.

**Git:** the repo is on GitHub (private): https://github.com/ediandrei2004/carval, branch `main`. The user is new to git, so Claude runs the git commands: commit + push after each finished piece of work, with clear messages. `.gitignore` excludes `.venv`, `*.pkl`/`*.h5`/`*.keras`, `CARValML/data/raw/`, and `_trash/`.

`_trash/` at the root holds files quarantined during the July 2026 debloat and the US-pipeline cut (old models, VIN experiment, the whole US pipeline incl. cars_raw.csv), structure preserved. Restore by moving back; the user deletes the folder once confident. Don't add to the codebase from there.

## Thesis (drives priorities as of 2026-10-07)

CARVal is the user's **bachelor's thesis**: app finished by ~February 2027, paper written after, due mid-June 2027. The supervisor wants the method choices justified:

- **Price estimation → classic ML (XGBoost).** Tabular data, where trees match or beat NNs and are easier to explain. A fully connected NN stays only as a comparison baseline (MAE/RMSE/R²).
- **Image recognition → CNN**, because classic ML does poorly on fine-grained images.

**Core features (build first):**
1. Price estimate with a range, not a single number (quantile regression; replaces the hardcoded ±7% and fake 0.82 confidence)
2. Photo upload → CNN top-3 make/model → user confirms → form auto-fills
3. SHAP explanation of what drove the price
4. Deal check: user enters an asking price → under / fair / overpriced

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

**Where we are (2026-10-14):** Phase 0 is done (git + GitHub, evaluation protocol, as-served evaluation, data audit, taxonomy, catalog for 81 brands, segments, German generations). eu_v4 is live, and the form was reworked (all brands, mobile.de-style model picker with versions, year-aware engines). **Next: Phase 1, real price ranges (quantile regression) + deal check.** Ranges should widen where data is thin (years or versions the model hasn't seen, brands without listings), which the form already flags. The user takes it step by step and reviews the app by clicking through it.

## Commands

**Run ML commands from `CARValML/`, using the project venv** (it also has fastapi/uvicorn for the API).

```powershell
cd CARValML
.venv\Scripts\python.exe -m src.train_eu [eu_v4|eu_v3|...]  # train (default eu_v4): val report, refit train+val, test score
.venv\Scripts\python.exe -m src.experiment_missing            # step-2 experiment -> reports/step2_missing_values.md
.venv\Scripts\python.exe -m src.audit_data                    # data audit measurements (~40s) -> reports/data_audit_measured.json; findings in reports/data_audit.md
.venv\Scripts\python.exe -m src.experiment_taxonomy           # taxonomy value test -> reports/taxonomy_experiment.md
.venv\Scripts\python.exe -m src.catalog                       # car catalog -> data/reference/catalog/*.csv (downloads source once)
.venv\Scripts\python.exe -m src.segments                      # draft segments for every catalog line from dimensions (after src.catalog)
.venv\Scripts\python.exe -m src.check_generations           # draft generations vs catalog phases -> reports/generation_check.csv
.venv\Scripts\python.exe -m src.experiment_generations      # old vs new generation features -> reports/generation_experiment.md
.venv\Scripts\python.exe -m src.evaluate_all                  # every version side by side + breakdowns + unseen-model test (~2 min) -> reports/full_evaluation.md
.venv\Scripts\python.exe -m src.evaluate_eu                   # baseline eval (~20s) -> reports/baseline_eval.{md,json}
.venv\Scripts\python.exe scripts\build_eu_ui_lookup.py        # -> writes carvalfrontend/public/lookup/*.json directly (catalog-driven, per brand)
#                                                               + data/processed/line_variant_family.json (the API needs it). Rerun after catalog/taxonomy changes.

# API (from CARValAPI/, same venv):
cd ..\CARValAPI
..\CARValML\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Frontend: npm run dev in carvalfrontend/ (expects API on 127.0.0.1:8000, see .env.local)
```

There are no tests. The frontend has ESLint (`npx eslint components app lib`) and a type check (`npx tsc --noEmit`); `npm run build` must pass. After a rebuild, restart `next start` (a stale server on port 3000 keeps serving the old build).

## Architecture

**Config-driven training.** `src/config.py` holds the `TrainingConfig` dataclass, `EU_CONFIG` (`eu_v1`, all 32 listing features), `EU_V2_CONFIG` (`eu_v2`, only the 15 `FORM_FEATURES`), `EU_V3_CONFIG` (`eu_v3` = eu_v2 + `native_missing` + `field_dropout=0.75`), and `EU_V4_CONFIG` (`eu_v4` = eu_v3 + taxonomy + real generations; **the live model** since 2026-10-14): feature lists, XGBoost hyperparameters, `version_tag`. The loader `src/data_loading_eu.py` produces every engineered column (year from registration_date, engine_liters from cc, equipment-list counts, car_age, km_per_year), so the model pipeline is just `ColumnTransformer → XGBRegressor`. With `native_missing` (eu_v3) numeric features pass through with NaN intact (XGBoost routes missing values) and blank categoricals become `"unknown"`, the same token the loader uses for missing descriptive values. Older configs impute median/most-frequent, which turned a blank drivetrain into "4WD". `field_dropout` adds a training-only copy with optional form-field groups blanked (`evaluation.field_dropout`). The whole thing is wrapped in `TransformedTargetRegressor` with `log1p`/`expm1` (models predict log-price internally). Prices are EUR; price cap 500k because the dataset is premium-heavy.

**Evaluation protocol** (`src/evaluation.py`, used by every model incl. future NN/baselines): a 70/15/15 train/val/test split assigned by md5 of the listing `id`, which stays stable when the dataset grows. Metrics are MAE/RMSE/R²/MAPE/MdAPE/within ±10%/±20%, plus segment tables (price band, make, age, generation known). **Tune on val, report on test.** `mask_to_form` reproduces what the API sends (`FORM_FEATURES` in `config.py` must mirror `_build_row`).

**Model versions** (test MAE, full form / minimal form): eu_v1 as served 8,384 / 18,044 · eu_v2 5,869 / 14,887 · eu_v3 5,989 / 8,899 · **eu_v4 (live since 2026-10-14)** 5,514 / 6,766 (eu_v3 + taxonomy + real generations, via `load_eu_enriched()`; `IDENTITY_FEATURES` in config count as known in the minimal form, because the planned form asks make → line → variant). eu_v4 is best or tied in nearly every breakdown; it went live together with the form's variant step. Unseen-model test (leave one model line out, 25 lines): median MdAPE 16.6% for both v3 and v4. v4 wins when a car fits its class (i3, V40, X6, A5) and loses when it doesn't (Q8 e-tron prices like an ICE big SUV, Citan like a V-Class, i10, XM). Next levers: a new-price estimate per variant, splitting VAN into small/large, EV-specific depreciation.

**Model registry.** Training writes `models/model_<version_tag>.pkl` and updates `models/model_registry.json`. Entries for deleted old versions (US v1–v4) were kept as metrics history; their .pkl files are in `_trash/`.

**Prediction path (API).** The predictor builds a one-row DataFrame with all EU columns (then selects the active config's features): identity from `_identity()` (model line, variant tier, model_family), brand tier and segment from the reference CSVs, generation from `assign_generations` (preloaded table), engineered values computed at request time (car_age, km_per_year), hp/liters regex-parsed from the engine label the form sends (e.g. "4.2L V8 petrol · 450 HP", from the catalog via the lookup builder), and NaN for everything the user can't know. eu_v4 uses native missing handling: numeric NaN goes to XGBoost as is, and blank text becomes "unknown". `/predict/curve` builds the identity once and only varies the mileage.

**Car taxonomy** (`src/taxonomy.py`, live in eu_v4): `apply_taxonomy(df)` adds `brand_tier` (1 budget to 6 luxury-exotic, from `data/reference/brand_tiers.csv`), `model_line` (A5/S5/RS5 → "A5"; X5/X5 M → "X5"; 911/991/992… → "911"), `segment` (A–F, SUV-B…SUV-F, MPV, VAN, PICKUP, SPORTS, GT, SUPER, from `data/reference/model_lines.csv`), and `variant_tier` (0 base, 1 sport, 2 performance, 3 halo; badge rules per brand, read from model name + `model_version`). **Cosmetic packages and trim lines (S line, AMG Line, M Sport, R-Line, N Line, Veloce) are deliberately not tiers.** The user's distinction: they're options, while S5/RS5/M4/Quadrifoglio are different cars. Both CSVs are meant for the user to review and edit; `reports/taxonomy_review.csv` lists every line × tier with median hp and price. Measured on val (eu_v3 + all taxonomy): full form −7%, minimal form −24%, rare models −4%. The form asks for the variant through the model picker's version chips.

**Car catalog** (`src/catalog.py`, built 2026-10-12): what each car *is*, independent of price data, so listings can be linked to a description of the car (the user's idea: a model with one A8 listing should still know it's a big premium limo like the 7 Series and S-Class, with known generations and engines). Source: gor3a/vehicle-makes-models v1.0.2 (**ODbL 1.0**, compiled from autoevolution.com; attribution required, and a published derived catalog must stay ODbL). Raw sqlite in `data/raw/vehicle-makes-models/` (gitignored). Scope: `data/reference/eu_makes.csv` (80 EU-sold brands, editable), models/phases active 1990+, **nothing starting in 2026** (user rule: no price baseline yet). Output in `data/reference/catalog/`: `lines.csv` (make, model_line, years, segment if known), `phases.csv` (dated facelift phases; the source's "generations" are really facelift phases), `engines.csv` (hp from the label when the source field disagrees; per engine a readable `variant` name and `variant_level`: A5 / S5 / RS 5, 3 Series / M340i / M3 / M3 CS, C-Class / C 43 AMG / C 63 AMG, 911 Carrera S / GTS / Turbo S / GT3 RS. The variant identity lives in the source *model* entry or the separate Mercedes-AMG make, never in the engine label, so it's carried through explicitly; Mercedes AMG level comes from the engine's badge number, cylinders, or hp; BMW M Performance from an M+2-3 digit code in the label), `source_model_map.csv` (every source name → model line, for review). Name cleanup folds body styles (Variant, T-Modell, 3/5 Doors…) and performance models (M3, RS Q8, 911 Turbo S, Golf R) into their lines via the taxonomy rules (link rates to the listings: see the Segments paragraph). The catalog still includes some non-EU models of EU brands (e.g. VW Atlas, Toyota Tundra), which is harmless. New brands' tiers in `brand_tiers.csv` are marked DRAFT for review.

**Segments for every catalog line** (`src/segments.py`, 2026-10-13): `model_lines.csv` now covers all 81 brands (1,630 lines). Columns are `segment_source` (`manual` = hand-set, never overwritten; `auto` = drafted) and `confidence`. Auto rules, in order: name keywords (pickups, vans, MPVs) → hypercar brands → low cars (era-adjusted height: ≤1.24 m + 400 hp = SUPER, ≥4.55 m = GT, else SPORTS) → SUVs (≥1.50 m tall, height/length ≥ 0.325, ≥ 4 m long) → A–F by era-adjusted length (+12 mm per year before 2018; mainstream brands capped: below 4.72 m → C, below 5.05 m → D). Agreement with the original hand-set rows: 92% exact-or-neighbouring class. Tall budget cars and hatchbacks (Dacia Logan/Sandero, ZOE, 307, Leaf, Jazz…) were corrected by hand as manual rows. Low-confidence auto rows are listed in `reports/segment_review.csv`. Catalog fixes made for this: make prefixes stripped (SKODA, CITROEN), regional aliases resolved to the European name (`_ALIAS_EU`: "Jazz / Fit" → Jazz, "Escudo / Grand Vitara" → Grand Vitara), trims/bodies folded (Combi, Scout, FR, SC…), dimensions + weight exported per engine. `data/reference/catalog_additions.csv` hand-adds models and phases the source lacks (A6 e-tron, Sprinter, BYD Seal/Seal U/Tang, smart #1/#3, Z4 G29, older Vito/Citan…). Listings → catalog: 99.8% linked to a line, 99.3% to a dated phase.

**Generations** (`data/reference/generations.csv` + `src/generations.py`, 2026-10-12): hand-drafted real generations (chassis code, years, facelift year, notes) for BMW, Mercedes, Audi, and Porsche (84% of listings), replacing the old lookup's wrong numbering (a 2019 A4 is now "A4 B9", not "gen 2"). `src/check_generations.py` cross-checks them against the catalog's phases: 210 confirmed, and every disagreement was explained (catalog gaps or mid-generation variant launches), so the user didn't have to review rows. `assign_generations(df)` adds gen_code, gen_index, gen_start, design_age, facelift (overlapping generations go to the newer one; electric listings prefer an "electric" generation, e.g. Macan EV; ±1-year registration grace). Measured: about the same accuracy as the old lookup (val MAE 5,593 → 5,572), because trees already infer generation from line + year when data is plentiful. Generations matter for rare models, cross-dataset linking, and explanations. Live in eu_v4 and named in the API's explanations ("A5 F5, after its facelift"). Known limit: in a changeover year the newer generation is assumed (a 2019 911 GT3 RS is labelled 992, though it was the last 991.2). Biggest remaining error: old cars (BMW 16+ years: 23% MdAPE vs ~8.5% for newer), where worn cars and collectible ones (E46 M3, E39 M5) get mixed up. The user is unconvinced by a fixed "collectible" flag (an E46 and a McLaren F1 are both collectibles); still open. **Other brands' generations are parked (user decision 2026-10-14):** an automatic attempt failed (engine overlap and length change between catalog phases don't separate facelifts from new generations), hand-drafting them is too much work for too little gain (<1% measured), and those brands are ~16% of listings. Revisit when new data (e.g. Romanian) makes them matter. Those cars get generation "unknown", which the model handles.

**Car-generation detection, legacy** (`src/generation_detection.py`): normalizes make/model into `model_family` (per-make heuristics for Audi/BMW/Mercedes naming), then assigns the old `generation_id` by year via `data/processed/generation_lookup.json`. eu_v4 still uses `model_family` as a feature but not the old generation_id/model_gen; real generations come from `src/generations.py`.

## Working style

- The user is newer to Python/ML tooling: state assumptions explicitly before nontrivial changes, and if a request has multiple reasonable interpretations, present them instead of picking one silently. Suggest the simpler approach when one exists.
- There is no test suite. Verification means actually running the affected piece — train script metrics, an API request via Invoke-RestMethod, the frontend page compiling — not just that the code imports.

## Gotchas

- `car_age` and `km_per_year` are computed from `datetime.now().year` (in the EU loader at training time, in the API predictor at request time), so predictions from an old pickled model shift as calendar years pass.
- The frontend's fuel options must match the dataset's `fuel_category` values exactly (`Gasoline`, `Diesel`, `Electric/Gasoline`, `Electric`, `Electric/Diesel`, `LPG`) — "Hybrid" or "Petrol" would one-hot to all-zeros and silently degrade the estimate.
- Data limits (see `reports/data_audit.md`): `had_accident` is unusable (3 True of 118k), condition fields are mostly "not stated", generations exist only for BMW/Mercedes/Audi/Porsche, and Audi families "RS", "e-tron", and "A6" wrongly merge different cars. Equipment lists are clean (149 standardized items). Prices are asking prices from 7 western-EU countries, and country matters (−8% MAE when known).
- **Python string escapes in patch scripts:** writing `\b` inside a non-raw heredoc string once produced invisible backspace characters in regexes (catalog.py, 2026-10-13). Edit regex code with the Edit tool, or scan for control characters afterwards.
- Trained `.pkl` files in `models/` and the raw data in `data/raw/` are large generated artifacts: regenerate rather than edit. Both are gitignored, so a fresh clone needs `python -m src.train_eu` and the AutoScout24 CSV.
- The user sometimes has CLAUDE.md open in VS Code; editing it on disk then causes "file is newer" save conflicts on their side. Mention it when editing CLAUDE.md.
