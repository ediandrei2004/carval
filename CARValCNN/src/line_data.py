"""Shared pieces of the model-line classifier: classes, the DVM training images, and the natural test photos."""
import csv
import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageFilter
from torch.utils.data import Dataset
from torchvision import transforms as T

ROOT = Path(__file__).resolve().parent.parent
LABELS = ROOT / "data" / "processed" / "dvm_labels.csv"
CLASSES = ROOT / "data" / "processed" / "dvm_classes.json"
IMAGES = ROOT / "data" / "raw" / "dvm" / "images"
BACKGROUNDS = ROOT / "data" / "backgrounds"
COMMONS = ROOT / "data" / "test_photos" / "commons"
COMMONS_TABLE = ROOT / "reference" / "commons_test_set.csv"
MINE = ROOT / "data" / "test_photos" / "mine"
IMAGE_SIZE = 300
MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
# DVM's backgrounds were removed to white; JPEG leaves them just below 255
WHITE = 245


def class_names():
    """Sorted "make|line" names; a name's position is the model's output index."""
    return sorted(f"{c['make']}|{c['line']}" for c in json.loads(CLASSES.read_text(encoding="utf-8")))


def load_rows(split, cap, names, seed=0):
    """DVM photos of one split, at most `cap` per class, chosen at random."""
    index = {n: i for i, n in enumerate(names)}
    per_class = defaultdict(list)
    with open(LABELS, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            key = f"{r['make']}|{r['line']}"
            if r["split"] == split and key in index:
                per_class[key].append(r["path"])
    rng = random.Random(seed)
    rows = []
    for key, paths in sorted(per_class.items()):
        rng.shuffle(paths)
        rows += [(p, index[key]) for p in paths[:cap]]
    return rows


def clean_backgrounds():
    """Scenes without a big vehicle in them, as judged by src/filter_backgrounds.py."""
    return [BACKGROUNDS / name for name in (BACKGROUNDS / "clean.txt").read_text(encoding="utf-8").split()]


def background_mask(rgb):
    """True where the cut-out's white background is: white pixels with a clear line to the image edge.

    A white car stays solid, because its panels are cut off from the edge by their outline.
    """
    white = rgb.min(axis=2) >= WHITE
    seen = np.logical_and.accumulate(white, axis=1) | np.logical_and.accumulate(white[:, ::-1], axis=1)[:, ::-1]
    seen |= np.logical_and.accumulate(white, axis=0) | np.logical_and.accumulate(white[::-1], axis=0)[::-1]
    return seen


def paste_on_background(car, scene, rng):
    """The cut-out on a random part of a scene, at a random size and place."""
    rgb = np.asarray(car)
    # shave the edge first: the removal leaves a white fringe, a giveaway no real photo has
    alpha = Image.fromarray((~background_mask(rgb)).astype(np.uint8) * 255).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(0.8))

    w, h = scene.size
    side = int(min(w, h) * rng.uniform(0.5, 1.0))
    x, y = rng.randint(0, w - side), rng.randint(0, h - side)
    canvas = scene.crop((x, y, x + side, y + side)).resize((IMAGE_SIZE, IMAGE_SIZE), Image.BILINEAR)

    size = int(IMAGE_SIZE * rng.uniform(0.75, 1.0))
    small = car.resize((size, size), Image.BILINEAR)
    small_alpha = alpha.resize((size, size), Image.BILINEAR)
    canvas.paste(small, (rng.randint(0, IMAGE_SIZE - size), rng.randint(0, IMAGE_SIZE - size)), small_alpha)
    return canvas


class DvmPasted(Dataset):
    """DVM cut-outs on real scenes. With train=False each photo always gets the same scene and placement."""

    def __init__(self, rows, train):
        self.rows = rows
        self.train = train
        self.scenes = clean_backgrounds()
        self.cache = {}
        normalize = [T.ToTensor(), T.Normalize(MEAN, STD)]
        self.tf = T.Compose([
            T.RandomHorizontalFlip(),
            T.RandomAffine(degrees=4, translate=(0.03, 0.03), scale=(0.95, 1.05)),
            T.ColorJitter(0.25, 0.25, 0.25, 0.02),
            T.RandomApply([T.GaussianBlur(5, (0.3, 1.5))], p=0.15),
            *normalize,
            T.RandomErasing(p=0.1, scale=(0.02, 0.1)),
        ]) if train else T.Compose(normalize)

    def __len__(self):
        return len(self.rows)

    def _scene(self, path):
        scene = self.cache.get(path)
        if scene is None:
            scene = Image.open(path).convert("RGB")
            scene.thumbnail((640, 640))
            self.cache[path] = scene
        return scene

    def __getitem__(self, i):
        path, label = self.rows[i]
        rng = random.Random() if self.train else random.Random(i)
        car = Image.open(IMAGES / path).convert("RGB")
        image = paste_on_background(car, self._scene(rng.choice(self.scenes)), rng)
        return self.tf(image), label


def natural_split(author):
    """dev: used while making decisions. final: only scored at the very end.

    By photographer, so one person's shots of a car can't land on both sides.
    """
    return "dev" if int(hashlib.md5(author.encode("utf-8")).hexdigest(), 16) % 2 == 0 else "final"


def load_commons(names):
    index = {n: i for i, n in enumerate(names)}
    rows = []
    with open(COMMONS_TABLE, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            key = f"{r['make']}|{r['line']}"
            if r["keep"] == "1" and key in index:
                rows.append({"path": str(COMMONS / r["file"]), "label": index[key], "class": key, "generation": r["generation"],
                             "split": natural_split(r["author"]), "source": "commons"})
    return rows


def load_mine(names):
    """The user's own photos: one folder per car, named "<make> <line> <body> <year>"."""
    alias = {"VW": "Volkswagen", "Mercedes": "Mercedes-Benz", "Vauxhall": "Opel"}
    rows = []
    for folder in sorted(p for p in MINE.iterdir() if p.is_dir()):
        words = folder.name.split()
        make = alias.get(words[0], words[0])
        rest = " " + " ".join(words[1:]).lower() + " "
        options = [n for n in names if n.split("|")[0] == make and f" {n.split('|')[1].lower()} " in rest]
        known = max(options, key=len) if options else None
        for photo in sorted(folder.iterdir()):
            if photo.suffix.lower() in (".jpg", ".jpeg", ".png"):
                rows.append({"path": str(photo), "label": names.index(known) if known else -1, "class": known or folder.name, "generation": "",
                             "split": "mine", "source": folder.name})
    return rows


def eval_transform():
    return T.Compose([T.Resize((IMAGE_SIZE, IMAGE_SIZE)), T.ToTensor(), T.Normalize(MEAN, STD)])


def seed_worker(_):
    torch.set_num_threads(1)
