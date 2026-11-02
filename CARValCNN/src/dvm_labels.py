"""Label table for the DVM-CAR photos of the German brands, in the price catalog's names.

Writes data/processed/dvm_labels.csv: one row per photo with brand, model line, body type,
year, ad, viewpoint and split. Photos of models we can't place (a bare "Mercedes 200", Alpina,
campers) get line "" and stay out of the classes.

python src/dvm_labels.py
"""
import collections
import csv
import hashlib
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DVM = ROOT / "data" / "raw" / "dvm"
CATALOG = ROOT.parent / "CARValML" / "data" / "reference" / "catalog" / "lines.csv"
OUT = ROOT / "data" / "processed" / "dvm_labels.csv"
CLASSES = ROOT / "data" / "processed" / "dvm_classes.json"

MAKES = {"Audi": "Audi", "BMW": "BMW", "Mercedes-Benz": "Mercedes-Benz", "Porsche": "Porsche",
         "Volkswagen": "Volkswagen", "Vauxhall": "Opel", "Opel": "Opel"}
VAL_SHARE = 0.15
# a body type below this share of a line's photos is treated as a wrong label (a 911 "SUV")
MIN_BODY_SHARE = 0.01
# a line gets a class with this many different cars; photos per ad would overstate it
MIN_ADS = 50
YEAR_GRACE = 1
# the catalog starts these lines late: the Passat CC from 2008 and the T5 Transporter are in the photos under these names
YEAR_START_FIX = {("Volkswagen", "CC"): 2008, ("Volkswagen", "Transporter"): 2003}

UNPLACED = {
    "Audi": {"A6 Unspecified"},
    "Mercedes-Benz": {"200", "220", "230", "320", "350", "500", "AMG"},
    "Volkswagen": {"California", "Campervan"},
    "Opel": {"Monaro", "VXR8"},
}
EXACT = {
    "Audi": {"Allroad": "A6", "TTS": "TT", "TT RS": "TT", "RS Q3": "Q3", "quattro": "Quattro"},
    "Mercedes-Benz": {"Amg Gt": "AMG GT", "CLC Class": "C-Class", "Citan Traveliner": "Citan", "SL Class": "SL",
                      "SLR McLaren": "SLR", "Vaneo": "VANEO", "Viano": "VIANO"},
    "Porsche": {"718 Boxster": "718 Boxster/Cayman", "718 Cayman": "718 Boxster/Cayman",
                "Boxster": "718 Boxster/Cayman", "Cayman": "718 Boxster/Cayman", "Carrera Gt": "Carrera GT"},
    "Volkswagen": {"Bora": "Jetta", "Caravelle": "Transporter", "Golf Plus": "Golf", "Golf SV": "Golf",
                   "Tiguan Allspace": "Tiguan"},
    "Opel": {"ADAM": "Adam", "Astra GTC": "Astra", "Combo Tour": "Combo", "Crossland X": "Crossland",
             "Grandland X": "Grandland", "Mokka X": "Mokka", "VX220": "Speedster", "Viva": "Karl",
             "Zafira Tourer": "Zafira"},
}
BODIES = {"Hatchback": "hatch", "Saloon": "saloon", "Estate": "estate", "Coupe": "coupe", "Convertible": "convertible",
          "SUV": "suv", "MPV": "mpv", "Pickup": "pickup", "Panel Van": "van", "Combi Van": "van", "Minibus": "van"}


def to_line(make, model):
    if model in UNPLACED.get(make, ()) or model.startswith("Alpina"):
        return ""
    if model in EXACT.get(make, {}):
        return EXACT[make][model]
    if make == "Audi":
        model = re.sub(r" (Cabriolet|Avant|Saloon|Allroad)$", "", model)
        if m := re.fullmatch(r"R?S(\d)", model):
            return "A" + m.group(1)
        if m := re.fullmatch(r"SQ(\d)", model):
            return "Q" + m.group(1)
    if make == "BMW":
        model = re.sub(r" (Gran Turismo|Gran Coupe)$", "", model)
        if m := re.fullmatch(r"M(\d)", model):
            return m.group(1) + " Series"
        if model in ("X5M", "X6M", "Z3M", "Z4M"):
            return model[:2]
    if make == "Mercedes-Benz":
        if m := re.fullmatch(r"([ABCEGMRSVX]) Class", model):
            return m.group(1) + "-Class"
        if m := re.fullmatch(r"(CLA|GLA|GLC|GLE|GLS|GL) Class", model):
            return m.group(1)
    if make == "Volkswagen":
        if model.startswith("Caddy"):
            return "Caddy"
        if model.startswith("Transporter"):
            return "Transporter"
    return model


def split_for(ad):
    return "val" if int(hashlib.md5(ad.encode()).hexdigest(), 16) % 10000 < VAL_SHARE * 10000 else "train"


def clean_row(row):
    return {k.strip(): (v or "").strip() for k, v in row.items()}


def main():
    catalog = {}
    with open(CATALOG, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["make"] in MAKES.values():
                end = int(float(r["year_end"])) if r["year_end"] else 2026
                catalog[(r["make"], r["model_line"])] = (int(float(r["year_start"])), end)

    bodies = {}
    with open(DVM / "tables" / "Ad_table.csv", encoding="utf-8", errors="replace", newline="") as f:
        for r in map(clean_row, csv.DictReader(f)):
            if r["Maker"] in MAKES:
                bodies[r["Adv_ID"]] = r["Bodytype"]

    on_disk = {name for _, _, files in os.walk(DVM / "images") for name in files}

    rows = []
    with open(DVM / "tables" / "Image_table.csv", encoding="utf-8", errors="replace", newline="") as f:
        for r in map(clean_row, csv.DictReader(f)):
            name = r["Image_name"]
            parts = name.split("$$")
            if parts[0] not in MAKES or name not in on_disk:
                continue
            brand, model, year, colour, gen_id, ad_no = parts[:6]
            make = MAKES[brand]
            ad = f"{gen_id}$${ad_no}"
            folder = [brand, model, year] + ([colour] if colour else [])
            rows.append({"path": "/".join(folder + [name]), "make": make, "dvm_model": model,
                         "line": to_line(make, model), "body_raw": BODIES.get(bodies.get(ad, ""), ""),
                         "year": int(year), "ad": ad, "viewpoint": r["Predicted_viewpoint"]})

    # names that aren't in the catalog can't fill the form: report them and leave them out
    not_in_catalog = collections.Counter()
    year_off = collections.Counter()
    body_counts = collections.defaultdict(collections.Counter)
    for row in rows:
        key = (row["make"], row["line"])
        if row["line"] and key not in catalog:
            not_in_catalog[key] += 1
            row["line"] = ""
        elif row["line"]:
            start, end = catalog[key]
            start = YEAR_START_FIX.get(key, start)
            if not start - YEAR_GRACE <= row["year"] <= end + YEAR_GRACE:
                year_off[key] += 1
                row["line"] = ""
        if row["line"]:
            body_counts[(row["make"], row["line"])][row["body_raw"]] += 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fields = ["path", "make", "dvm_model", "line", "body", "year", "ad", "viewpoint", "split"]
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fields, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            counts = body_counts.get((row["make"], row["line"]), {})
            total = sum(counts.values()) or 1
            share = counts[row["body_raw"]] / total if counts else 0
            row["body"] = row["body_raw"] if share >= MIN_BODY_SHARE else ""
            row["split"] = split_for(row["ad"])
            w.writerow(row)

    placed = [r for r in rows if r["line"]]
    print(f"{len(rows):,} German photos, {len(placed):,} placed on a catalog line, in {len({r['ad'] for r in rows}):,} ads")
    print(f"body type known for {sum(bool(r['body']) for r in placed) / len(placed):.1%} of placed photos")
    print(f"val share by photos: {sum(r['split'] == 'val' for r in rows) / len(rows):.1%}")
    print("left out, not in the catalog:", not_in_catalog.most_common())
    print("left out, year outside the line's years:", year_off.most_common(25))
    unplaced = collections.Counter(r["dvm_model"] for r in rows if not r["line"])
    print("all photos left out, by DVM model (top 25):", unplaced.most_common(25))
    ads = collections.defaultdict(set)
    for r in placed:
        ads[(r["make"], r["line"])].add(r["ad"])
    classes = sorted(k for k, v in ads.items() if len(v) >= MIN_ADS)
    CLASSES.write_text(json.dumps([{"make": m, "line": l, "ads": len(ads[(m, l)])} for m, l in classes], indent=1), encoding="utf-8")
    print(f"{len(classes)} classes with {MIN_ADS}+ ads, {sum(r['make'] and (r['make'], r['line']) in set(classes) for r in placed):,} photos")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
