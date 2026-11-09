"""List DVM photos where almost nothing survived the background removal, so training can skip them.

python src/find_empty_photos.py   writes data/processed/dvm_empty.txt; photos stay on disk
"""
import csv
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from line_data import EMPTY, IMAGES, LABELS, background_mask

MIN_SHARE = 0.05
# the user wants the CPU kept well away from full load
WORKERS = 6


def car_share(path):
    return path, 1.0 - float(background_mask(np.asarray(Image.open(IMAGES / path).convert("RGB"))).mean())


def main():
    with open(LABELS, encoding="utf-8", newline="") as f:
        paths = [r["path"] for r in csv.DictReader(f) if r["line"]]
    with Pool(WORKERS) as pool:
        shares = pool.map(car_share, paths, chunksize=500)
    empty = sorted(p for p, s in shares if s < MIN_SHARE)
    EMPTY.write_text("\n".join(empty) + "\n", encoding="utf-8")
    values = np.array([s for _, s in shares])
    for limit in (0.01, 0.02, 0.05, 0.10, 0.15, 0.20):
        print(f"car covers under {limit:.0%} of the frame: {(values < limit).sum():,} photos", flush=True)
    print(f"{len(empty):,} of {len(paths):,} listed in {EMPTY}", flush=True)


if __name__ == "__main__":
    main()
