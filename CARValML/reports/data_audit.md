# Data audit: AutoScout24 EU dataset (2026-10-12)

What does the dataset really contain, and what is each kind of information
worth to the price model? This feeds the design document.

Sources: exploratory checks run during the audit session, plus the
reproducible measurements in `src/audit_data.py` → `data_audit_measured.json`.
Unless noted, accuracy numbers are on the **validation** split, using the live
model's setup (eu_v3: form features, native missing values, field dropout).

---

## A. Model-family grouping (`src/generation_detection.py`)

391 families from 620 raw model names. Grouping variants of one model into a
family (BMW 116…M140 → "1 Series"; C 180…C 63 AMG → "C-Class") is fine, because
engine power separates them when it is known.

**Errors found (all fixable):**

| Family | What is wrongly merged | Price spread p10–p90 |
|---|---|---|
| Audi "RS" | RS Q8 (209) + RS Q3 (107) + RS e-tron GT (18) | EUR 47k – 170k |
| Audi "e-tron" | e-tron SUV (327) + e-tron GT sports car (47) | EUR 24k – 102k |
| Audi "A6" | combustion A6 (1,900) + electric A6 e-tron (286) + A6 allroad (94) | EUR 29k – 85k |

Cause: the rules were written for the US dataset's naming ("RS 5"), and the EU
names ("RS Q8", "Q6 e-tron") fall through to "first word".

**Other findings:**
- Porsche 911 is split across five families ("911", "991", "992", "997", "996").
  The codes are generations of one car. Labels are reliable (≤2% outside their
  era), so this is a naming issue, not a data-quality issue.
- **Generation is only known for BMW, Mercedes, Audi, Porsche** (80–99%).
  Every other make, about 20k listings (Alfa, Volvo, Suzuki, …), has none.
- Known lookup bug: generation numbering can be off (a 2019 A4 shown as "gen 2").

## B. Trims in `model_version` (99% filled)

Free text, multilingual, mixing trim and equipment words
("Targa 4S SportChrono+ Bose", "40 TDI S line Aut.*NAVI*LED"). Each make has a
recognizable trim vocabulary; 37–71% of listings per make contain a known trim word.

**Premium vs. the median of the same model and year (engine unknown):**

| Trim | Listings | Premium |
|---|---|---|
| Alfa Romeo Quadrifoglio | 203 | +93% |
| Porsche Turbo S | 1,086 | +34% |
| Porsche GT3 | 1,164 | +30% |
| Audi Competition | 392 | +18% |
| Volvo R-Design | 555 | +7% |
| Porsche GTS | 2,735 | +6% |
| BMW M Sport / Competition | 10,436 / 1,298 | +6% / +6% |
| Alfa Romeo Veloce | 1,440 | +5% |
| Mercedes AMG Line | 2,080 | +3% |
| Audi S line | 4,392 | +1% |
| Porsche Carrera (base) | 4,400 | −10% |

With engine power known (same model, year, 25 hp band), almost all of these
fall to within ±5%, and adding trim keywords to the model improves it only 2%.

**Conclusion:** a trim carries mostly the same information as the engine.
Performance variants matter a lot; style and comfort lines (S line, AMG Line,
M Sport) barely matter. For the form, "which version?" (Carrera / GTS / Turbo S)
is a user-friendly way to get engine-level information.

## C. Equipment (four standardized lists, ~92–94% filled)

149 distinct items with clean English names (45 comfort, 37 safety,
16 entertainment, 58 extra). Many are near-universal (ABS 85%, airbags 84–87%)
and carry little information.

| Equipment known to the model | MAE | MdAPE | within ±10% |
|---|---|---|---|
| none (eu_v3) | 6,056 | 8.6% | 56.3% |
| top 5 items | 5,895 | 8.5% | 57.3% |
| top 10 items | 5,794 | 8.2% | 58.4% |
| top 20 items | 5,615 | 7.9% | 59.9% |
| all 149 items | 5,471 | 7.5% | 61.7% |

Most informative items (XGBoost gain): electrically adjustable seats, 360°
camera, leather seats, seat ventilation, electric tailgate, shift paddles,
parking camera, sport seats, head-up display, rain sensor. These are markers
of a high-spec car rather than valuable on their own.

**Conclusion:** equipment is worth about −10% error, spread over many items.
A 20-item checklist gets about two thirds of that. All items are available
automatically when the user pastes an ad (buyer journey).

## D. Condition fields

| Field | Content | Usable? |
|---|---|---|
| had_accident | 118,379 False, **3 True** | **No.** Accident cars aren't listed (or the field is never set), so the model can't learn what an accident costs from this data |
| has_full_service_history | 57% True / 43% False | Yes; False likely means "not stated" |
| non_smoking | 48% True / 52% False | Same caveat |
| nr_prev_owners | 45% unknown; 1 owner 39%, 2 owners 12% | Yes, half missing |

Adding service history, non-smoking and owners improves the model by only 2%.

**Conclusion:** condition is the weakest part of this dataset. That's a real
limitation: for cheap and old cars, condition matters most. Accident impact,
if the app asks about it, would need another source or a documented assumption.

## Seller and market

Dealer flag + country: −8% error, nearly as much as all equipment. Listings
come from DE 39%, IT 20%, NL 15%, BE 8%, ES 7%, AT 6%, FR 5%. **The same car
has a different price in different countries.** This confirms that valuation
is market-specific, which matters for any Romanian-market plans.

## E. How accurate can it get? (noise floor)

7,743 listings have at least two "twins": same make, model, version text,
year, fuel, gearbox and 10k-km band. Comparing each to the median of its twins:

- median deviation **3.0%**, within ±10%: 85%, within ±20%: 97%

Twins are often listed by the same dealer, so this is optimistic. Realistically,
the floor for asking prices is around 3–5%.

| | MdAPE |
|---|---|
| live model, full form | 8.6% |
| with everything in the listing | 7.2% |
| noise floor (twins) | ~3% |

The gap between 7.2% and ~3% is information the dataset doesn't have (real
condition, exact spec, photos) plus model limitations.

## Summary for the design document

1. **Data volume is not the bottleneck** (learning curve: 50%→100% of the data
   gives −2.5%). Information is. Rare models (<50 training rows, 14% MdAPE)
   are the exception, where more data does help.
2. Value of information, from most to least: **engine/trim** (largest, already
   in the form) > **equipment** (−10%) ≈ **market/seller** (−8%) >
   condition (−2%) ≈ trim words beyond the engine (−2%). Everything together: −14%.
3. Fix before building on it: Audi family merges, 911 split, generations only
   for 4 makes.
4. Limitations to state in the thesis: asking prices not sale prices;
   accident history unusable; 25 premium-heavy makes; 2025 snapshot; western-EU markets.
