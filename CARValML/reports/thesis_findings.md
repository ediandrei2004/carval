# Findings for the thesis

*The source reports and figures named below are on the GitHub branch `archive`, under `CARValML/reports/`.*

A running list of results worth writing up, with the numbers and where they come from.
Each section points to the full report that reproduces it.

---

## 1. A car catalog lets a new priced dataset link itself (2026-10-17)

*Report: `dataset_de2023.md`. Code: `src/catalog_link.py`, `src/data_loading_de2023.py`.*

**The dataset.** "Germany Used Cars Dataset 2023" (Kaggle, wspirat, CC0) has 251k AutoScout24 Germany listings. After cleaning, 237,853 remain.

**Linking it.** It was linked to our catalog (ODbL, from autoevolution.com) using only make, model name, year, power and fuel:

| Linked to | Share of listings |
|---|---|
| a model line | 97.6% |
| a dated facelift phase | 96.2% |
| a single engine displacement | 70.5% |

The remaining listings are mostly commercial vans, which the catalog source doesn't cover.

**Is the engine match right?** It was checked on the AutoScout24 2025 data, which states the true displacement. 74% of those listings were matched, and **97.2% of the matches were correct within 0.1 L**. When several displacements fit the same power, the size is left unknown instead of guessed.

**What the dataset added:**
- 29 brands with no listings before (Skoda 13k, Seat 11k, Toyota 7k, Peugeot, Fiat, Mini, Dacia…)
- VW went from 349 to 32.8k listings
- Mercedes older than 2 years went from 1 to 23.9k

**Side effect.** Linking the second dataset exposed catalog errors, which were then fixed:
- Tesla "Model S" was stored as "Model"
- every Hyundai Tucson was filed as ix35
- hand-added lines were missing
- some lines were duplicated in different capitalisations

## 2. Datasets from different years: count age at the listing date (2026-10-17)

*Analysis: same-car comparison between the 2023 and 2025 snapshots (German listings only).*

**The trap.** Take the same model year in both snapshots, e.g. a 2020 A6 in 2023 vs a 2020 A6 in 2025. Its price falls **20.6% on average**. The car aged two years in between, and its median mileage rose from 67k to 95k km.

**The market itself barely moved.** Comparing the same *age at listing* instead (a 4-year-old car in 2023 vs a 4-year-old car in 2025), the difference is only **−2.6%**.

**Conclusion.** If ages are counted from today, two datasets collected in different years give "the same" car two prices about 20% apart. Counting age at the listing date and adding the listing year as a feature (`listing_year`) turns the time difference into depreciation information instead of noise.

**Bonus.** The same comparison measures depreciation per model directly. Over the two years, a 2021 BMW X1 lost 32% and a 2020 Audi A3 9%.

## 3. A second dataset needs more model capacity (2026-10-17/18)

*Reports: `sources_experiment.md` (validation), `eu_v6_comparison.md` (test).*

Adding the Germany 2023 data with the old model size (600 trees, depth 8) made the AutoScout24 cars *worse*: validation MAE €5,888 vs €5,528. The errors grew evenly in every country and brand, with no price shift between the datasets. That points to a model too small for 3× more and far more varied data, not to datasets that conflict.

Validation results, AutoScout24 cars (MAE):

| Variant | Full form | Minimal form |
|---|---|---|
| AutoScout24 only, 600 trees / depth 8 | €5,528 | €6,866 |
| both datasets, 600 / 8 | €5,888 | €7,291 |
| both datasets, German rows weighted 0.5 | €5,771 | €7,113 |
| AutoScout24 only, 1500 / 10 | €5,281 | €6,667 |
| both datasets, 1500 / 10 | €5,408 | €6,745 |
| **both datasets, 3000 / 10** | **€5,292** | **€6,643** |

The control row (AutoScout24 only with the bigger model) shows that **the gain on the old cars comes from model size, not from the second dataset.** With enough capacity, the second dataset costs nothing on the old cars (a tie). It halves the error on German cars (validation MAE €2,948 vs €5,892) and adds the new brands.

**Final test** (eu_v6 vs eu_v5, the same 16,158 AutoScout24 test cars):

| | eu_v5 | eu_v6 |
|---|---|---|
| MAE, full form | €5,358 | **€5,148** (−3.9%) |
| MAE, minimal form | €6,680 | **€6,526** |
| brands with <1,000 listings before | €5,872 | **€5,231** (−10.9%) |

eu_v6 is better in every brand, age and price breakdown. The 80% price band still covers 80.6% of real prices. On German test cars from brands eu_v5 never saw, the median error is 6.6%.

## 4. Would more data help? The learning curve (2026-10-18)

*Report: `learning_curve.md`; figure: `figures/learning_curve.png`.*

The eu_v6 model was trained on 10%, 25%, 50%, 75% and 100% of the training data (24k–242k listings). Each was scored on the same validation cars, grouped by how many comparable listings a car has (same make, line and version within ±2 model years).

Median % error, full form:

| Training listings | 24k | 61k | 121k | 182k | 242k |
|---|---|---|---|---|---|
| all cars | 8.89% | 8.27% | 7.97% | 7.82% | 7.73% |
| 200+ comparables | 8.17% | 7.73% | 7.46% | 7.37% | 7.31% |
| 10–49 comparables | 13.14% | 11.52% | 10.48% | 10.10% | 10.01% |
| under 10 comparables | 21.87% | 19.95% | 17.27% | 17.30% | 16.06% |

- **Common cars are close to a floor.** For cars with 200+ comparables, the last doubling (121k → 242k) gained only 0.15 points. A rough power-law extrapolation gives ~7.1% at 1M listings and a floor near 6.8%. The rest is noise the data can't explain: condition, equipment, and seller pricing (identical cars are listed ~8% apart).
- **Rare cars are still improving fast.** Under 10 comparables: 21.9% → 16.1%, still falling steeply. Their error isn't noise; it's missing data.
- **Implication.** More data helps where it fills gaps (rare models, old cars, new markets such as Romania), not as raw volume. A million more listings like the current ones would move the overall error from 7.7% to about 7.5%. More *information per car* (condition, equipment, country) would lower the floor itself.
- **Caveat.** The model size was fixed. Finding 3 shows that much more data also needs a bigger model.

**Follow-up (2026-12-05, eu_v9): bringing the 2023 listings to 2025 prices.** `listing_year` lets the model tell the
markets apart, but the app and the thesis still showed "2023 and 2025" prices. `src/price_index.py` measures the
2023→2025 shift on matched cells (same make, line, variant tier, age at listing, fuel, 25k km band; at least 3
listings on each side; training rows only), per fuel group × age band, shrunk toward the overall shift, and rescales
the 2023 prices with it:

| fuel | 0-1 y | 2-4 y | 5-8 y | 9-14 y | 15+ y |
|---|---|---|---|---|---|
| petrol | −7.7% | −1.3% | +4.2% | +5.2% | −7.6% |
| diesel | −2.7% | −6.2% | +0.1% | −0.8% | +10.1% |
| electric | −9.0% | −14.3% | −4.3% | | |
| plug-in hybrid | −7.4% | −4.3% | −4.7% | | |

Overall −2.2% (1,390 cells, 43,202 listings), in line with DAT's −1.6% for 2025. Electric cars lost the most, as the
EV price war would predict; nearly-new cars got cheaper, older petrol cars dearer. Accuracy stays the same (eu_v8 vs
eu_v9: AS24 test MAE 5,021 vs 5,025; Germany 2023 at the listed prices 2,774 vs 2,758), so the point is honesty, not
accuracy: every training price is now a 2025 price. Pitfall worth a sentence in the thesis: scored against the
*adjusted* 2023 prices, eu_v9 looks 8.7% better than eu_v8, purely because only eu_v9 learned the adjustment.
(`reports/compare_eu_v8_eu_v9.md`, `data/processed/eu_v9_price_index.csv`.)

## 5. "More km never raises the price": a constraint that didn't hold, and a fix that did (2026-10-26)

*Reports: `monotone_experiment.md`, `mileage_smoothing.md`. Code: `src/mileage_curve.py`.*

**The problem.** A 2012 RS 5 was priced lower at 90k km than at 200k km. Across 4,000 test cars, **3,888 raw price-vs-mileage curves rose somewhere** by more than 0.5%. Tree models learn the mileage effect from data, and they wiggle where data is thin.

**XGBoost's built-in monotone constraints didn't work here.** With the quantile objective, XGBoost re-fits leaf values after each tree, which breaks the constraint: 388 of 500 curves still rose. On top of that, it cost ~2% accuracy.

**Post-processing did work.** Isotonic regression on each car's predicted curve, per quantile, in log space.

**The detail that mattered:** the car's own mileage must be in the curve, and weighted. The model has learned real price steps at round mileages (99,000 vs 100,000 km). Reading a car's price between 10k grid points cost ~7% MAE, while including the exact mileage cost nothing.

Weight choice on val (MAE):

| Variant | MAE |
|---|---|
| raw | 4,083 |
| grid only | 4,382 |
| weight 1 | 4,258 |
| weight 3 | 4,176 |
| weight 10 | 4,117 |
| weight 30 | 4,096 |

Weight 10 was chosen (MdAPE 7.90% vs 7.93% raw).

**Test** (served eu_v7, 4,000 cars): MAE €3,614 vs €3,615 raw, 80% band coverage 80.1% both. Every curve is now non-increasing.

## Side findings to keep in mind

- **Country.** Without a country field, the model prices Dutch and Austrian cars 6–8% too low and German ones ~3% too high. The form doesn't ask for the country yet.
- **One device.** CPU and GPU training differ slightly (median 1.5% in predictions), so all thesis numbers come from the GPU.
