"""A small network that learns the user's hand-sorted junk picks (src/junk_review.py), then scores every DVM photo.

python src/junk_detector.py train   5 folds for honest scores (outputs/junk_oof.csv), then models/junk_detector.pt on all picks
python src/junk_detector.py scan    scores all photos -> data/processed/dvm_junk_scores.csv; nothing is removed or deleted
python src/junk_detector.py skip    the skip list training uses -> data/processed/dvm_junk.txt (photos stay on disk)

The skip list is every photo scored SKIP_FROM or more, with the user's hand checks winning both ways: photos they marked
junk while sorting are added, and photos they kept while sorting or in the spot check (src/junk_check.py) are left in.
The user's spot check of 400 flagged photos: 7 of 200 scored 0.5+ were good photos, 50 of 200 scored 0.3-0.5.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

import torch
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms as T
from torchvision.models import EfficientNet_B0_Weights, efficientnet_b0

sys.path.insert(0, str(Path(__file__).resolve().parent))
from line_data import EMPTY, IMAGES, JUNK, LABELS, MEAN, ROOT, STD, seed_worker

PICKS = ROOT / "reference" / "junk_picks.json"
KEEPS = ROOT / "reference" / "junk_check_keeps.json"
SKIP_FROM = 0.3  # approved by the user on 2026-11-09
SAMPLE = ROOT / "reference" / "junk_review_sample.csv"
OOF = ROOT / "outputs" / "junk_oof.csv"
MODEL = ROOT / "models" / "junk_detector.pt"
SCORES = ROOT / "data" / "processed" / "dvm_junk_scores.csv"
SIZE, BATCH, EPOCHS, FOLDS = 224, 32, 8, 5
# the main training is usually running too, and the user wants the CPU kept well away from full load
WORKERS = 3
DEVICE = "cuda"


class Photos(Dataset):
    def __init__(self, paths, labels, train):
        self.paths, self.labels = paths, labels
        base = [T.Resize((SIZE, SIZE))]
        if train:
            base += [T.RandomHorizontalFlip(), T.ColorJitter(0.2, 0.2, 0.2, 0.02)]
        self.tf = T.Compose(base + [T.ToTensor(), T.Normalize(MEAN, STD)])

    def __len__(self):
        return len(self.paths)

    def __getitem__(self, i):
        return self.tf(Image.open(IMAGES / self.paths[i]).convert("RGB")), float(self.labels[i])


def new_model(pretrained=True):
    model = efficientnet_b0(weights=EfficientNet_B0_Weights.IMAGENET1K_V1 if pretrained else None)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, 1)
    return model


def loader(paths, labels, train):
    return DataLoader(Photos(paths, labels, train), batch_size=BATCH if train else BATCH * 2, shuffle=train, drop_last=train,
                      num_workers=WORKERS, pin_memory=True, worker_init_fn=seed_worker)


def fit(paths, labels):
    model = new_model().to(DEVICE)
    data = loader(paths, labels, True)
    optimizer = torch.optim.AdamW([{"params": model.features.parameters(), "lr": 1e-4}, {"params": model.classifier.parameters(), "lr": 5e-4}], weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.OneCycleLR(optimizer, [1e-4, 5e-4], total_steps=len(data) * EPOCHS, pct_start=0.15)
    # junk is the rarer answer, so its mistakes count more
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=torch.tensor((len(labels) - sum(labels)) / max(sum(labels), 1), device=DEVICE))
    scaler = torch.amp.GradScaler("cuda")
    model.train()
    for _ in range(EPOCHS):
        for x, y in data:
            x, y = x.to(DEVICE, non_blocking=True), y.to(DEVICE, non_blocking=True)
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast("cuda"):
                loss = loss_fn(model(x).squeeze(1), y)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            scheduler.step()
    return model


@torch.no_grad()
def score(model, paths):
    model.eval()
    out = []
    for x, _ in loader(paths, [0] * len(paths), False):
        with torch.autocast("cuda"):
            out += torch.sigmoid(model(x.to(DEVICE, non_blocking=True)).squeeze(1).float()).tolist()
    return out


def report(rows, title):
    print(f"\n{title}: {len(rows)} photos, {sum(r['picked'] for r in rows)} marked junk")
    print("  flag above | flagged | really junk | junk caught | good photos lost")
    good = sum(1 - r["picked"] for r in rows) or 1
    junk = sum(r["picked"] for r in rows) or 1
    for limit in (0.3, 0.5, 0.7, 0.9, 0.95):
        flagged = [r for r in rows if r["score"] >= limit]
        hits = sum(r["picked"] for r in flagged)
        print(f"  {limit:10.2f} | {len(flagged):7d} | {hits / max(len(flagged), 1):11.1%} | {hits / junk:11.1%} | {(len(flagged) - hits) / good:.1%}", flush=True)


def train():
    picks = json.loads(PICKS.read_text(encoding="utf-8"))
    picked, seen = set(picks["picked"]), set(picks["seen"])
    with open(LABELS, encoding="utf-8", newline="") as f:
        ads = {r["path"]: r["ad"] for r in csv.DictReader(f)}
    with open(SAMPLE, encoding="utf-8", newline="") as f:
        rows = [{"path": r["path"], "source": r["source"], "picked": int(r["path"] in picked)} for r in csv.DictReader(f) if r["path"] in seen]
    # by ad, because several photos of one car must not land on both sides
    for r in rows:
        r["fold"] = int(hashlib.md5(ads[r["path"]].encode("utf-8")).hexdigest(), 16) % FOLDS

    for fold in range(FOLDS):
        train_part = [r for r in rows if r["fold"] != fold]
        test_part = [r for r in rows if r["fold"] == fold]
        model = fit([r["path"] for r in train_part], [r["picked"] for r in train_part])
        for r, s in zip(test_part, score(model, [r["path"] for r in test_part])):
            r["score"] = s
        del model
        torch.cuda.empty_cache()
        print(f"fold {fold + 1}/{FOLDS} done", flush=True)

    OOF.parent.mkdir(exist_ok=True)
    with open(OOF, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["path", "source", "picked", "score"])
        for r in sorted(rows, key=lambda r: -r["score"]):
            w.writerow([r["path"], r["source"], r["picked"], f"{r['score']:.4f}"])
    report(rows, "Everything (scored by models that never saw the photo)")
    report([r for r in rows if r["source"] == "random"], "Random half only (the junk rate real photos have)")

    model = fit([r["path"] for r in rows], [r["picked"] for r in rows])
    torch.save(model.state_dict(), MODEL)
    print(f"saved {MODEL}", flush=True)


def scan():
    empty = set(EMPTY.read_text(encoding="utf-8").split("\n"))
    with open(LABELS, encoding="utf-8", newline="") as f:
        paths = [r["path"] for r in csv.DictReader(f) if r["line"] and r["path"] not in empty]
    model = new_model(pretrained=False)
    model.load_state_dict(torch.load(MODEL, map_location="cpu"))
    values = score(model.to(DEVICE), paths)
    with open(SCORES, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["path", "score"])
        w.writerows((p, f"{s:.4f}") for p, s in zip(paths, values))
    print(f"scored {len(paths):,} photos -> {SCORES}", flush=True)


def skip():
    sorting = json.loads(PICKS.read_text(encoding="utf-8"))
    marked_junk = set(sorting["picked"])
    kept = (set(sorting["seen"]) - marked_junk) | set(json.loads(KEEPS.read_text(encoding="utf-8"))["picked"])
    with open(SCORES, encoding="utf-8", newline="") as f:
        flagged = {r["path"] for r in csv.DictReader(f) if float(r["score"]) >= SKIP_FROM}
    junk = (flagged | marked_junk) - kept
    JUNK.write_text("\n".join(sorted(junk)), encoding="utf-8")
    print(f"skip list: {len(junk):,} photos ({len(flagged):,} flagged, {len(marked_junk - flagged):,} more from hand sorting, "
          f"{len(flagged & kept):,} kept by hand) -> {JUNK}", flush=True)


if __name__ == "__main__":
    {"train": train, "scan": scan, "skip": skip}[sys.argv[1]]()
