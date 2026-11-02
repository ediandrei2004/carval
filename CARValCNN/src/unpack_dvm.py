"""Unpack DVM-CAR photos: every photo of the German brands, plus 1 ad in 20 of every other brand.

Whole ads are kept together, because one ad holds several photos of the same car.
Safe to rerun: photos already on disk are skipped.

python src/unpack_dvm.py
"""
import hashlib
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ZIP = ROOT / "data" / "raw" / "dvm" / "resized_DVM_v2.zip"
OUT = ROOT / "data" / "raw" / "dvm" / "images"
GERMAN = {"Audi", "BMW", "Mercedes-Benz", "Porsche", "Volkswagen", "Vauxhall", "Opel"}
OTHER_EVERY = 20


def keep(name):
    brand = name.split("$$")[0]
    if brand in GERMAN:
        return True
    ad = name.rsplit("$$", 1)[0]
    return int(hashlib.md5(ad.encode()).hexdigest(), 16) % OTHER_EVERY == 0


def main():
    written = skipped = 0
    with zipfile.ZipFile(ZIP) as z:
        infos = [i for i in z.infolist() if i.filename.lower().endswith(".jpg")]
        for n, info in enumerate(infos, 1):
            parts = info.filename.split("/")
            if ".." in parts or not keep(parts[-1]):
                continue
            dest = OUT.joinpath(*parts[1:])
            if dest.exists() and dest.stat().st_size == info.file_size:
                skipped += 1
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(dest, "wb") as out:
                shutil.copyfileobj(src, out)
            written += 1
            if written % 50000 == 0:
                print(f"{n:,} of {len(infos):,} checked, {written:,} written", flush=True)
    print(f"done: {written:,} written, {skipped:,} already there, in {OUT}", flush=True)


if __name__ == "__main__":
    main()
