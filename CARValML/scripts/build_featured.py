"""
The featured cars on the home page: hand-picked specs, priced by the running API.

Usage (from CARValML/, with the API running on 127.0.0.1:8000; any Python, no packages needed):
    python scripts\\build_featured.py
    -> carvalfrontend/data/featured.json   (rerun after a new model goes live, then rebuild the frontend)

To add a car, add an entry to CARS below. Every entry is checked against the form's own lists
(carvalfrontend/public/lookup/<brand>.json): the version, year, engine, gearbox and drive must be
ones the form offers, so the card's link opens the form with exactly this car. The price is never
typed by hand; it is the API's answer for that car.

Photos are not part of this file: drop one at carvalfrontend/public/featured/<slug>.jpg
(see carvalfrontend/DESIGN.md).
"""
import json
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

FRONTEND = Path(__file__).resolve().parents[2] / "carvalfrontend"
LOOKUP_DIR = FRONTEND / "public" / "lookup"
OUT = FRONTEND / "data" / "featured.json"
API = "http://127.0.0.1:8000"

# slug      names the photo file (public/featured/<slug>.jpg); never change it once photos exist
# title     the name on the card, without the year
# make / line / variant / tier   as the form names them (the lookup files)
# hp        picks the engine among those the version had that year; liters only where two share a power
# facts     short true facts shown after the engine, which comes from the catalog
CARS = [
    dict(slug="audi-rs6-avant-c8", title="Audi RS 6 Avant", make="Audi", line="A6", variant="RS6", tier=2,
         generation="C8", year=2021, km=45_000, hp=600, gearbox="Automatic", drive="4WD",
         facts=["twin-turbo", "quattro", "estate only"]),
    dict(slug="porsche-911-carrera-s-992", title="Porsche 911 Carrera S", make="Porsche", line="911",
         variant="911 Carrera S", tier=1, generation="992", year=2020, km=30_000, hp=450,
         gearbox="Automatic", drive="Rear Wheel Drive", facts=["twin-turbo boxer", "8-speed PDK", "rear-wheel drive"]),
    dict(slug="bmw-m3-competition-g80", title="BMW M3 Competition", make="BMW", line="3 Series", variant="M3", tier=2,
         generation="G20", year=2022, km=35_000, hp=510, gearbox="Automatic", drive="Rear Wheel Drive",
         facts=["twin-turbo", "8-speed automatic", "rear-wheel drive"]),
    dict(slug="mercedes-amg-c63s-w205", title="Mercedes-AMG C 63 S", make="Mercedes-Benz", line="C-Class",
         variant="C 63 AMG", tier=2, generation="W205", year=2019, km=60_000, hp=510,
         gearbox="Automatic", drive="Rear Wheel Drive", facts=["twin-turbo", "rear-wheel drive"]),
    dict(slug="aston-martin-vantage-2020", title="Aston Martin Vantage", make="Aston Martin", line="Vantage",
         variant="Vantage", tier=0, year=2020, km=25_000, hp=510, gearbox="Automatic", drive="Rear Wheel Drive",
         facts=["twin-turbo engine from Mercedes-AMG", "8-speed automatic", "rear-wheel drive"]),
    dict(slug="vw-golf-r-mk8", title="Volkswagen Golf R", make="Volkswagen", line="Golf", variant="Golf R", tier=2,
         generation="Mk8", year=2022, km=40_000, hp=320, gearbox="Automatic", drive="4WD",
         facts=["turbo", "4Motion all-wheel drive", "DSG"]),
    dict(slug="porsche-718-cayman-gts-40", title="Porsche 718 Cayman GTS 4.0", make="Porsche", line="718 Boxster/Cayman",
         variant="718 Cayman GTS", tier=1, generation="982", year=2021, km=20_000, hp=400,
         gearbox="Manual", drive="Rear Wheel Drive", facts=["naturally aspirated boxer", "6-speed manual", "mid-engined"]),
    dict(slug="bmw-m5-competition-f90", title="BMW M5 Competition", make="BMW", line="5 Series", variant="M5", tier=2,
         generation="G30", year=2019, km=70_000, hp=625, gearbox="Automatic", drive="4WD",
         facts=["twin-turbo", "M xDrive all-wheel drive"]),
]


def _slug(make: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in make.lower()).strip("-")


def _from_lookup(car: dict) -> tuple[dict, dict, dict]:
    """The car's line, version and engine in the form's lists; stops with a clear message if the form can't offer it."""
    name = f"{car['slug']}:"
    lines = json.loads((LOOKUP_DIR / f"{_slug(car['make'])}.json").read_text(encoding="utf-8"))["lines"]
    line = next((l for l in lines if l["line"] == car["line"]), None)
    if not line or not line["has_data"]:
        sys.exit(f"{name} no market data for {car['make']} {car['line']}")
    variant = next((v for v in line["variants"] if v["name"] == car["variant"] and v["tier"] == car["tier"]), None)
    if not variant:
        sys.exit(f"{name} the {car['line']} has no version {car['variant']!r} at tier {car['tier']}")
    if car["year"] not in variant["years"]:
        sys.exit(f"{name} no {car['variant']} in {car['year']}")
    gens = [g["code"] for g in line.get("generations", []) if g["from"] <= car["year"] <= (g["to"] or 9999)]
    if car.get("generation") and car["generation"] not in gens:
        sys.exit(f"{name} generation {car['generation']} wasn't built in {car['year']} (built then: {gens})")
    engines = [e for e in variant["engines"]
               if e["hp"] == car["hp"] and car["year"] in e["years"]
               and ("liters" not in car or e["liters"] == car["liters"])
               and (not car.get("generation") or not e.get("gens") or car["generation"] in e["gens"])]
    if len(engines) != 1:
        sys.exit(f"{name} {len(engines)} engines with {car['hp']} HP in {car['year']}; "
                 f"offered: {[e['label'] for e in variant['engines'] if car['year'] in e['years']]}")
    for key, offered in (("gearbox", variant["transmissions"]), ("drive", variant["drivetrains"])):
        if car[key] not in offered:
            sys.exit(f"{name} {car[key]!r} isn't offered ({offered})")
    return line, variant, engines[0]


def _predict(request: dict) -> dict:
    req = urllib.request.Request(f"{API}/predict", data=json.dumps(request).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    cars, market_years = [], set()
    for car in CARS:
        line, _, engine = _from_lookup(car)
        # the same request the form sends for this car (carvalfrontend/lib/api.ts)
        request = {"manufacturer": car["make"], "model": car["line"], "variant": car["variant"],
                   "variant_tier": car["tier"], "year": car["year"], "mileage": car["km"],
                   "engine": engine["label"], "transmission": car["gearbox"], "drivetrain": car["drive"],
                   "fuel_type": engine["fuel"]}
        if car.get("generation"):
            request["generation"] = car["generation"]
        res = _predict(request)
        market_years.add(res.get("market_year"))
        cars.append({
            "slug": car["slug"], "title": car["title"], "segment": line["segment"],
            "facts": [engine["label"].replace(" · ", ", "), *car["facts"]],
            "request": request,
            "fair_price": round(res["predicted_price"], -2),
            "typical_low": round(res["typical_low"], -2), "typical_high": round(res["typical_high"], -2),
            "comparable": res["support"]["comparable_listings"],
        })
        print(f"[FEATURED] {car['year']} {car['title']:<28} {car['km']:>7,} km  EUR {cars[-1]['fair_price']:>9,.0f}"
              f"  ({cars[-1]['typical_low']:,.0f} - {cars[-1]['typical_high']:,.0f}, {cars[-1]['comparable']} similar)")
    if len(market_years) != 1:
        sys.exit(f"the API priced the cars in different market years: {market_years}")
    data = {"generated": datetime.now().isoformat(timespec="seconds"), "market_year": market_years.pop(), "cars": cars}
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"[FEATURED] {len(cars)} cars -> {OUT}")


if __name__ == "__main__":
    main()
