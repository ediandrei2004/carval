"""Shared pieces of the model-line classifier: classes, the DVM training images, and the natural test photos."""
import csv
import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageEnhance, ImageFilter
from torch.utils.data import Dataset
from torchvision import transforms as T

ROOT = Path(__file__).resolve().parent.parent
LABELS = ROOT / "data" / "processed" / "dvm_labels.csv"
CLASSES = ROOT / "data" / "processed" / "dvm_classes.json"
EMPTY = ROOT / "data" / "processed" / "dvm_empty.txt"
JUNK = ROOT / "data" / "processed" / "dvm_junk.txt"  # from src/junk_detector.py skip; photos stay on disk
IMAGES = ROOT / "data" / "raw" / "dvm" / "images"
BACKGROUNDS = ROOT / "data" / "backgrounds"
NIGHT_BACKGROUNDS = BACKGROUNDS / "night"
COMMONS = ROOT / "data" / "test_photos" / "commons"
COMMONS_TABLE = ROOT / "reference" / "commons_test_set.csv"
MINE = ROOT / "data" / "test_photos" / "mine"
IMAGE_SIZE = 300
MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
# DVM's backgrounds were removed to white; JPEG leaves them just below 255
WHITE = 245
# share of training photos lit each way; the rest stay as daytime photos
LIGHT_SHARES = (("night", 0.15), ("glare", 0.08), ("black", 0.05))
NIGHT_TINTS = ((1.12, 0.95, 0.72), (0.82, 0.93, 1.2), (1.0, 1.0, 1.0))  # sodium street lights, cold LED or moonlight, neutral


def class_names():
    """Sorted "make|line" names; a name's position is the model's output index."""
    return sorted(f"{c['make']}|{c['line']}" for c in json.loads(CLASSES.read_text(encoding="utf-8")))


def load_rows(split, cap, names, seed=0):
    """DVM photos of one split, at most `cap` per class, chosen at random."""
    index = {n: i for i, n in enumerate(names)}
    empty = set()
    for skip_list in (EMPTY, JUNK):
        if skip_list.exists():
            empty |= set(skip_list.read_text(encoding="utf-8").split("\n"))
    per_class = defaultdict(list)
    with open(LABELS, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            key = f"{r['make']}|{r['line']}"
            if r["split"] == split and key in index and r["path"] not in empty:
                per_class[key].append(r["path"])
    rng = random.Random(seed)
    rows = []
    for key, paths in sorted(per_class.items()):
        rng.shuffle(paths)
        rows += [(p, index[key]) for p in paths[:cap]]
    return rows


def clean_backgrounds(folder=BACKGROUNDS):
    """Scenes without a big vehicle in them, as judged by src/filter_backgrounds.py."""
    listed = folder / "clean.txt"
    return [folder / name for name in listed.read_text(encoding="utf-8").split()] if listed.exists() else []


def background_mask(rgb):
    """True where the cut-out's white background is: white pixels with a clear line to the image edge.

    A white car stays solid, because its panels are cut off from the edge by their outline.
    """
    white = rgb.min(axis=2) >= WHITE
    seen = np.logical_and.accumulate(white, axis=1) | np.logical_and.accumulate(white[:, ::-1], axis=1)[:, ::-1]
    seen |= np.logical_and.accumulate(white, axis=0) | np.logical_and.accumulate(white[::-1], axis=0)[::-1]
    return seen


def paste_on_background(car, scene, rng, car_gain=1.0):
    """The cut-out on a random part of a scene, at a random size and place."""
    rgb = np.asarray(car)
    # shave the edge first: the removal leaves a white fringe, a giveaway no real photo has
    alpha = Image.fromarray((~background_mask(rgb)).astype(np.uint8) * 255).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(0.8))

    w, h = scene.size
    side = int(min(w, h) * rng.uniform(0.5, 1.0))
    x, y = rng.randint(0, w - side), rng.randint(0, h - side)
    canvas = scene.crop((x, y, x + side, y + side)).resize((IMAGE_SIZE, IMAGE_SIZE), Image.BILINEAR)

    size = int(IMAGE_SIZE * rng.uniform(0.75, 1.0))
    small = ImageEnhance.Brightness(car).enhance(car_gain).resize((size, size), Image.BILINEAR)
    small_alpha = alpha.resize((size, size), Image.BILINEAR)
    canvas.paste(small, (rng.randint(0, IMAGE_SIZE - size), rng.randint(0, IMAGE_SIZE - size)), small_alpha)
    return canvas


def add_glows(a, rng, count, radius, strength, colour):
    """Soft bright spots: street lights, headlights, the sun in the lens."""
    ys, xs = np.mgrid[:a.shape[0], :a.shape[1]].astype(np.float32)
    for _ in range(count):
        cx, cy, r = rng.uniform(0, a.shape[1]), rng.uniform(0, a.shape[0]), rng.uniform(*radius)
        glow = np.exp(-((xs - cx) ** 2 + (ys - cy) ** 2) / (2 * r * r))[..., None]
        a = a + glow * rng.uniform(*strength) * np.array(colour, dtype=np.float32)
    return a


def to_image(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def make_night(image, rng, darken=True):
    """A night photo: dark, tinted, grainy, with a few lights. darken=False for scenes that are already dark."""
    a = np.asarray(image, dtype=np.float32) / 255
    if darken:
        a = rng.uniform(0.3, 0.7) * a ** rng.uniform(1.4, 2.4)
    a = a * np.array(rng.choice(NIGHT_TINTS), dtype=np.float32)
    a = add_glows(a, rng, rng.randint(0, 3), (8, 40), (0.3, 0.9), (1.0, 0.85, 0.6))
    grain = np.random.default_rng(rng.getrandbits(32)).normal(0, rng.uniform(0.005, 0.03), a.shape)
    return to_image(a + grain)


def make_glare(image, rng):
    """The sun in the lens: one big bright patch and washed-out shadows."""
    a = np.asarray(image, dtype=np.float32) / 255
    veil = rng.uniform(0.03, 0.18)
    a = a * (1 - veil) + veil
    return to_image(add_glows(a, rng, 1, (40, 110), (0.35, 0.8), (1.0, 0.95, 0.85)))


def pick_light(rng):
    roll = rng.random()
    for light, share in LIGHT_SHARES:
        if roll < share:
            return light
        roll -= share
    return "day"


class DvmPasted(Dataset):
    """DVM cut-outs on real scenes. With train=False each photo always gets the same scene and placement."""

    def __init__(self, rows, train):
        self.rows = rows
        self.train = train
        self.scenes = clean_backgrounds()
        self.night_scenes = clean_backgrounds(NIGHT_BACKGROUNDS)
        self.cache = {}
        normalize = [T.ToTensor(), T.Normalize(MEAN, STD)]
        self.tf = T.Compose([
            T.RandomHorizontalFlip(),
            T.RandomAffine(degrees=4, translate=(0.03, 0.03), scale=(0.95, 1.05)),
            T.ColorJitter(0.5, 0.35, 0.35, 0.02),
            # any colour of car on any model, so colour stops being a clue
            T.RandomApply([T.ColorJitter(hue=0.5)], p=0.3),
            T.RandomGrayscale(p=0.2),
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
        return self.tf(self.compose(car, rng, pick_light(rng) if self.train else "day")), label

    def compose(self, car, rng, light):
        if light == "black":
            shade = rng.randint(0, 25)
            return paste_on_background(car, Image.new("RGB", (640, 640), (shade, shade, shade)), rng, rng.uniform(0.4, 0.9))
        if light == "night" and self.night_scenes and rng.random() < 0.7:
            image = paste_on_background(car, self._scene(rng.choice(self.night_scenes)), rng, rng.uniform(0.3, 0.7))
            return make_night(image, rng, darken=False)
        image = paste_on_background(car, self._scene(rng.choice(self.scenes)), rng)
        if light == "night":
            return make_night(image, rng)
        return make_glare(image, rng) if light == "glare" else image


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
