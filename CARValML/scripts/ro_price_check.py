"""
A hand-check of Romanian prices: cars common in Romania, each at a precise spec, with what our data and our app say.
The user looks up the same spec on Autovit.ro and OLX.ro and fills in the asking prices; comparing the two measures
how far the model (western-EU, mostly German asking prices) is off in Romania. Option B of the Romanian-data plan:
measure and correct, rather than train on Romanian listings (user's choice, 2026-11-12).

Usage (from CARValML/, CPU only):
    .venv\\Scripts\\python.exe scripts\\ro_price_check.py
-> data/romania/ro_price_check.csv (opens in Excel; the user fills the ro_price_* columns)

Per car:
  - the spec is the most common engine (fuel + power) of that model and year in our listings, the standard version
    (no S/RS/M/AMG), at the typical mileage for that year +/- 25%
  - our_listings_median_eur: median asking price of our listings with that spec (2023 and 2025 listings mixed; the
    share from 2023 is shown, since those cars were two years younger when listed)
  - our_app_eur: what the app quotes for that spec today (2025 market prices, age counted in 2025)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent / "CARValAPI"))

from src.config import CONFIGS  # noqa: E402
from src.data_sources import load_training_frame  # noqa: E402

OUT = ROOT / "data" / "romania" / "ro_price_check.csv"
MIN_LISTINGS = 15

# cars common on Autovit/OLX, each at two or three ages; (make, model line as the catalog spells it, years)
CARS = [
    ("Volkswagen", "Golf", [2012, 2017, 2021]), ("Volkswagen", "Passat", [2011, 2016, 2020]),
    ("Volkswagen", "Tiguan", [2018]), ("Skoda", "Octavia", [2013, 2018, 2021]), ("Skoda", "Superb", [2017]),
    ("Dacia", "Logan", [2015, 2019]), ("Dacia", "Duster", [2016, 2020]), ("Dacia", "Sandero", [2018]),
    ("Renault", "Megane", [2016]), ("Renault", "Clio", [2018]), ("Ford", "Focus", [2015, 2019]),
    ("Opel", "Astra", [2014, 2018]), ("Toyota", "Corolla", [2020]), ("Hyundai", "Tucson", [2018]),
    ("Kia", "Ceed", [2019]), ("Nissan", "Qashqai", [2017]), ("Audi", "A4", [2013, 2018]), ("Audi", "A6", [2016]),
    ("Audi", "Q5", [2017]), ("BMW", "3 Series", [2013, 2018]), ("BMW", "5 Series", [2016]), ("BMW", "X5", [2015]),
    ("Mercedes-Benz", "C-Class", [2015, 2019]), ("Mercedes-Benz", "E-Class", [2017]),
]
FUEL_WORD = {"Gasoline": "petrol", "Diesel": "diesel", "Electric/Gasoline": "petrol hybrid",
             "Electric/Diesel": "diesel hybrid", "LPG": "LPG", "CNG": "natural gas"}


def _round_km(x: float, step: int = 10_000) -> int:
    return int(round(x / step) * step)


def main() -> None:
    from app.schemas.car_schema import CarInput
    from app.services.predictor import predict_car_price

    print("loading our listings (about a minute) ...", flush=True)
    df = load_training_frame(CONFIGS["eu_v7"].sources)
    df = df[(df["variant_tier"] == 0) & df["engine_hp"].notna() & df["price"].notna()]
    rows, skipped = [], []
    for make, line, years in CARS:
        car = df[(df["manufacturer"] == make) & (df["model_line"] == line)]
        for year in years:
            cell = car[car["year"] == year]
            if len(cell) < MIN_LISTINGS:
                skipped.append(f"{make} {line} {year}: {len(cell)} listings")
                continue
            # the most common engine of that model and year (fuel + power)
            fuel, hp = cell.groupby(["fuel_type", "engine_hp"]).size().idxmax()
            spec = cell[(cell["fuel_type"] == fuel) & (cell["engine_hp"].between(hp * 0.97, hp * 1.03))]
            km = spec["mileage"].median()
            lo, hi = _round_km(km * 0.75), _round_km(km * 1.25)
            same = spec[spec["mileage"].between(lo, hi)]
            if len(same) < MIN_LISTINGS:
                skipped.append(f"{make} {line} {year} {fuel} {hp:.0f} HP: {len(same)} listings in the km range")
                continue
            liters = spec["engine_liters"].median()
            engine = (f"{liters:.1f}L " if pd.notna(liters) else "") + f"{FUEL_WORD.get(fuel, fuel)} · {int(hp)} HP"
            quote = predict_car_price(CarInput(manufacturer=make, model=line, year=int(year), mileage=_round_km(km, 5_000),
                                               variant_tier=0, engine=engine, fuel_type=fuel))
            share_2023 = (same["listing_year"] == 2023).mean() if "listing_year" in same else np.nan
            rows.append({
                "car": f"{make} {line}", "year": year, "fuel": FUEL_WORD.get(fuel, fuel),
                "engine": f"{liters:.1f} L" if pd.notna(liters) else "", "power_hp": int(hp),
                "mileage_from_km": lo, "mileage_to_km": hi, "gearbox": "any",
                "our_listings_median_eur": int(same["price"].median()), "our_listings_count": len(same),
                "our_listings_from_2023": f"{share_2023:.0%}" if pd.notna(share_2023) else "",
                "our_app_eur": int(round(quote["predicted_price"], -1)),
                "our_app_range_eur": f"{int(round(quote['price_range_low'], -2))}-{int(round(quote['price_range_high'], -2))}",
                # each Romanian listing's price AND its km: the app is re-priced at exactly that mileage afterwards,
                # since our km ranges come mostly from 2023 listings and today's cars have driven further
                **{col: "" for i in range(1, 6) for col in (f"ro_price_{i}_eur", f"ro_km_{i}")},
                "ro_site_notes": "",
            })
            print(f"  {make} {line} {year}: {fuel} {hp:.0f} HP, {lo:,}-{hi:,} km, {len(same)} listings", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT, index=False, encoding="utf-8-sig")  # the BOM makes Excel read the "·" right
    print(f"\n{len(rows)} cars -> {OUT}")
    if skipped:
        print("skipped (too few of our listings to compare):\n  " + "\n  ".join(skipped))


ENTRIES = ROOT / "data" / "romania" / "ro_price_entries.xlsx"
ROWS_PER_CAR = 10  # room for 5 Romanian and 5 German private listings per car


def entry_table() -> None:
    """An Excel table for typing in the listings, one row per listing (price, year, country, km, seller, site),
    with each car's spec and our numbers repeated on its rows. Built from ro_price_check.csv, which stays as it is.
    Never overwrites a table that already exists, since it may hold the user's entries."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    if ENTRIES.exists():
        raise SystemExit(f"{ENTRIES} already exists; not overwriting it (it may hold entries)")
    cars = pd.read_csv(OUT, encoding="utf-8-sig")
    wb = Workbook()
    ws = wb.active
    ws.title = "Listings"
    spec_cols = ["Car", "Spec (what to search for)", "Our listings median €", "Our app €"]
    entry_cols = ["Price €", "Year", "Country (RO/DE)", "Mileage km", "Seller (private/dealer)", "Site", "Notes / link"]
    ws.append(spec_cols + entry_cols)
    grey = PatternFill("solid", fgColor="E7E6E6")
    head = PatternFill("solid", fgColor="3DBB7C")
    for c in ws[1]:
        c.font, c.fill, c.alignment = Font(bold=True), head, Alignment(wrap_text=True, vertical="center")
    for r in cars.itertuples():
        km = f"{r.mileage_from_km // 1000}-{r.mileage_to_km // 1000}k km"
        engine = f"{r.engine} " if isinstance(r.engine, str) and r.engine else ""
        spec = f"{r.year} (±1), {r.fuel}, {engine}{r.power_hp} HP, around {km}, any gearbox"
        for _ in range(ROWS_PER_CAR):
            ws.append([r.car, spec, r.our_listings_median_eur, r.our_app_eur] + [None] * len(entry_cols))
            for c in ws[ws.max_row][:len(spec_cols)]:
                c.fill = grey
    widths = [22, 52, 14, 11, 10, 7, 11, 12, 14, 12, 40]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = w
    ws.row_dimensions[1].height = 32
    ws.freeze_panes = "E2"  # car info and the header stay in view while typing
    ws.auto_filter.ref = ws.dimensions
    last = ws.max_row
    country = DataValidation(type="list", formula1='"RO,DE"', allow_blank=True)
    seller = DataValidation(type="list", formula1='"private,dealer"', allow_blank=True)
    ws.add_data_validation(country)
    ws.add_data_validation(seller)
    country.add(f"G2:G{last}")
    seller.add(f"I2:I{last}")
    wb.save(ENTRIES)
    print(f"{len(cars)} cars x {ROWS_PER_CAR} rows -> {ENTRIES}")


if __name__ == "__main__":
    entry_table() if "--entries" in sys.argv else main()
