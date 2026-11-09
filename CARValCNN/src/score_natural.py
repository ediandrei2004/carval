"""Score a model on real photos: crop to the car, then read top-1 and top-3, split by brand and generation.

python src/score_natural.py rough_v1             the dev half, plus the user's own photos
python src/score_natural.py rough_v1 --set final the untouched half: only for the finished model
Writes reports/cnn_<name>_<set>.md and outputs/<name>_<set>.csv.
"""
import argparse
import collections
import csv
import json
import sys
from pathlib import Path

import torch
from PIL import Image, ImageOps
from torchvision.models.detection import FasterRCNN_ResNet50_FPN_V2_Weights, fasterrcnn_resnet50_fpn_v2
from torchvision.transforms.functional import to_tensor

sys.path.insert(0, str(Path(__file__).resolve().parent))
from car_crop import DETECT_SIZE, crop_to_car, pick_box
from line_data import LABELS, ROOT, eval_transform, load_commons, load_mine
from train_line import build_model

BOXES = ROOT / "data" / "processed" / "natural_boxes.json"
GENERATIONS = ROOT.parent / "CARValML" / "data" / "reference" / "generations.csv"


@torch.no_grad()
def find_boxes(paths, device):
    """Car boxes per photo, kept on disk: the detector only ever needs to see a photo once."""
    known = json.loads(BOXES.read_text(encoding="utf-8")) if BOXES.exists() else {}
    todo = [p for p in paths if p not in known]
    if todo:
        detector = fasterrcnn_resnet50_fpn_v2(weights=FasterRCNN_ResNet50_FPN_V2_Weights.COCO_V1).to(device).eval()
        for i, path in enumerate(todo, 1):
            image = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
            scale = min(1.0, DETECT_SIZE / max(image.size))
            small = image.resize((int(image.width * scale), int(image.height * scale)))
            out = detector([to_tensor(small).to(device)])[0]
            box = pick_box(out["boxes"].tolist(), out["labels"].tolist(), out["scores"].tolist(), small.width, small.height)
            known[path] = [c / scale for c in box] if box else None
            if i % 200 == 0:
                print(f"  found cars in {i}/{len(todo)} photos", flush=True)
        BOXES.parent.mkdir(exist_ok=True)
        BOXES.write_text(json.dumps(known), encoding="utf-8")
        del detector
        torch.cuda.empty_cache()
    return known


def training_photos_per_generation():
    """How many DVM photos each generation has, by year, with changeover years going to the newer generation."""
    table = collections.defaultdict(list)
    with open(GENERATIONS, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            table[f"{r['make']}|{r['model_line']}"].append((int(r["gen_start"]), int(r["gen_end"] or 2026), r["generation"]))
    counts = collections.Counter()
    with open(LABELS, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if not r["line"] or r["split"] != "train":
                continue
            key = f"{r['make']}|{r['line']}"
            options = [g for g in table.get(key, []) if g[0] <= int(r["year"]) <= g[1]]
            if options:
                counts[(key, max(options)[2])] += 1
    return counts


def band(n):
    if n == 0:
        return "no training photos"
    if n < 200:
        return "1-199 training photos"
    return "200+ training photos"


def rate(rows):
    return sum(r["top1"] for r in rows) / len(rows), sum(r["top3"] for r in rows) / len(rows)


def table_lines(title, groups, min_n=1):
    lines = [f"\n## {title}\n", "| | Photos | Top-1 | Top-3 |", "|---|---:|---:|---:|"]
    for key, rows in groups:
        if len(rows) >= min_n:
            t1, t3 = rate(rows)
            lines.append(f"| {key} | {len(rows)} | {t1:.1%} | {t3:.1%} |")
    return lines


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--set", default="dev", choices=["dev", "final"])
    parser.add_argument("--gray", action="store_true", help="score black-and-white copies, to see how much the model leans on colour")
    args = parser.parse_args()
    tag = f"{args.name}_{args.set}" + ("_gray" if args.gray else "")

    device = "cuda"
    saved = torch.load(ROOT / "models" / f"{args.name}.pt", map_location="cpu", weights_only=False)
    names = saved["names"]
    rows = [r for r in load_commons(names) if r["split"] == args.set]
    mine = load_mine(names)
    boxes = find_boxes([r["path"] for r in rows + mine], device)

    model = build_model(len(names), pretrained=False)
    model.load_state_dict(saved["state"])
    model.to(device).eval()
    tf = eval_transform()

    def predict(batch):
        images = []
        for r in batch:
            image = ImageOps.exif_transpose(Image.open(r["path"])).convert("RGB")
            crop = crop_to_car(image, boxes[r["path"]])
            images.append(tf(ImageOps.grayscale(crop).convert("RGB") if args.gray else crop))
        with torch.no_grad(), torch.autocast("cuda"):
            probs = model(torch.stack(images).to(device)).softmax(dim=1)
        top = probs.topk(3, dim=1)
        for r, idx, p in zip(batch, top.indices.tolist(), top.values.tolist()):
            r["pred"] = [names[i] for i in idx]
            r["conf"] = p
            r["top1"] = idx[0] == r["label"]
            r["top3"] = r["label"] in idx

    for start in range(0, len(rows), 32):
        predict(rows[start:start + 32])
    if mine:
        predict(mine)

    train_counts = training_photos_per_generation()
    for r in rows:
        r["band"] = band(train_counts[(r["class"], r["generation"])]) if r["generation"] else ""

    t1, t3 = rate(rows)
    no_box = sum(boxes[r["path"]] is None for r in rows)
    lines = [f"# CNN {args.name}: real photos, {args.set} set{' (black and white)' if args.gray else ''}\n",
             f"Wikimedia Commons photos, cropped to the car by a detector. DVM val top-1 of this model: {saved['val_top1']:.1%} (cut-outs on scenes, so it flatters).\n",
             f"**Top-1 {t1:.1%}, top-3 {t3:.1%}** on {len(rows)} photos in {len(names)} classes. Random guessing would be {1 / len(names):.1%} / {3 / len(names):.1%}. No car found in {no_box} photos (centre crop used)."]

    by_make = collections.defaultdict(list)
    for r in rows:
        by_make[r["class"].split("|")[0]].append(r)
    lines += table_lines("By brand", sorted(by_make.items()))

    by_band = collections.defaultdict(list)
    for r in rows:
        if r["band"]:
            by_band[r["band"]].append(r)
    lines += table_lines("By how many training photos the car's generation has (top-up photos only)", sorted(by_band.items()))

    by_gen = collections.defaultdict(list)
    for r in rows:
        if r["generation"]:
            by_gen[f"{r['class'].replace('|', ' ')} {r['generation']} ({train_counts[(r['class'], r['generation'])]:,} train)"].append(r)
    worst = sorted(by_gen.items(), key=lambda kv: rate(kv[1])[1])
    lines += table_lines("Generations by top-3, weakest first", worst, min_n=2)

    by_class = collections.defaultdict(list)
    for r in rows:
        by_class[r["class"].replace("|", " ")].append(r)
    lines += table_lines("Models by top-1, weakest first", sorted(by_class.items(), key=lambda kv: rate(kv[1])[0]), min_n=3)

    confused = collections.Counter((r["class"].replace("|", " "), r["pred"][0].replace("|", " ")) for r in rows if not r["top1"])
    lines += ["\n## Most common mix-ups\n", "| Real car | Model said | Photos |", "|---|---|---:|"]
    lines += [f"| {a} | {b} | {n} |" for (a, b), n in confused.most_common(25)]

    if mine:
        lines += ["\n## The user's own photos\n", "| Photo | Top 3 |", "|---|---|"]
        for r in mine:
            guess = ", ".join(f"{p.replace('|', ' ')} {c:.0%}" for p, c in zip(r["pred"], r["conf"]))
            lines.append(f"| {r['source']} / {Path(r['path']).name} | {guess} |")

    report = ROOT / "reports" / f"cnn_{tag}.md"
    report.parent.mkdir(exist_ok=True)
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")

    out = ROOT / "outputs" / f"{tag}.csv"
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["path", "class", "generation", "top1", "top3", "pred1", "conf1", "pred2", "conf2", "pred3", "conf3"])
        for r in rows + mine:
            w.writerow([r["path"], r["class"], r["generation"], int(r["top1"]), int(r["top3"]), r["pred"][0], f"{r['conf'][0]:.3f}", r["pred"][1], f"{r['conf'][1]:.3f}", r["pred"][2], f"{r['conf'][2]:.3f}"])
    print(f"top-1 {t1:.1%}, top-3 {t3:.1%} on {len(rows)} photos; report: {report}", flush=True)


if __name__ == "__main__":
    main()
