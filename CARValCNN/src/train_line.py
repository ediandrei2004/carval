"""Train the model-line classifier (flat version: one answer, the model line) on the GPU.

python src/train_line.py rough_v1 --train-cap 1500 --epochs 5
Writes models/<name>.pt (the best epoch on DVM val) and outputs/<name>_history.json.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader
from torchvision.models import EfficientNet_B3_Weights, efficientnet_b3

sys.path.insert(0, str(Path(__file__).resolve().parent))
from line_data import ROOT, DvmPasted, class_names, load_rows, seed_worker

BATCH = 48
# the user wants the CPU kept well away from full load; decoding small JPEGs doesn't need more
WORKERS = 6


def build_model(n_classes, pretrained=True):
    model = efficientnet_b3(weights=EfficientNet_B3_Weights.IMAGENET1K_V1 if pretrained else None)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, n_classes)
    return model


@torch.no_grad()
def evaluate(model, loader, device):
    model.eval()
    top1 = top3 = n = 0
    for x, y in loader:
        x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
        with torch.autocast("cuda"):
            best = model(x).topk(3, dim=1).indices
        top1 += (best[:, 0] == y).sum().item()
        top3 += (best == y[:, None]).any(dim=1).sum().item()
        n += len(y)
    return top1 / n, top3 / n


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--train-cap", type=int, default=1500)
    parser.add_argument("--val-cap", type=int, default=150)
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--max-steps", type=int, default=0, help="stop each epoch early, for a quick test")
    args = parser.parse_args()

    torch.manual_seed(0)
    device = "cuda"
    names = class_names()
    train_rows, val_rows = load_rows("train", args.train_cap, names), load_rows("val", args.val_cap, names)
    print(f"{len(names)} classes, {len(train_rows):,} train photos, {len(val_rows):,} val photos", flush=True)

    labels = torch.tensor([y for _, y in train_rows])
    weights = 1.0 / torch.bincount(labels, minlength=len(names)).float()[labels]
    sampler = torch.utils.data.WeightedRandomSampler(weights, len(train_rows))
    kwargs = dict(num_workers=WORKERS, pin_memory=True, persistent_workers=True, worker_init_fn=seed_worker, prefetch_factor=2)
    train_loader = DataLoader(DvmPasted(train_rows, True), batch_size=BATCH, sampler=sampler, drop_last=True, **kwargs)
    val_loader = DataLoader(DvmPasted(val_rows, False), batch_size=BATCH * 2, **kwargs)

    model = build_model(len(names)).to(device)
    head = list(model.classifier.parameters())
    backbone = list(model.features.parameters())
    optimizer = torch.optim.AdamW([{"params": backbone, "lr": args.lr / 3}, {"params": head, "lr": args.lr}], weight_decay=1e-4)
    steps = args.max_steps or len(train_loader)
    scheduler = torch.optim.lr_scheduler.OneCycleLR(optimizer, [args.lr / 3, args.lr], total_steps=steps * args.epochs, pct_start=0.1)
    loss_fn = nn.CrossEntropyLoss(label_smoothing=0.1)
    scaler = torch.amp.GradScaler("cuda")

    out = ROOT / "models" / f"{args.name}.pt"
    history, best = [], -1.0
    for epoch in range(1, args.epochs + 1):
        model.train()
        started = time.time()
        total = seen = 0
        for step, (x, y) in enumerate(train_loader, 1):
            x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast("cuda"):
                loss = loss_fn(model(x), y)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            scheduler.step()
            total += loss.item() * len(y)
            seen += len(y)
            if step % 200 == 0:
                print(f"epoch {epoch} step {step}/{steps} loss {total / seen:.3f} {seen / (time.time() - started):.0f} img/s", flush=True)
            if step >= steps:
                break
        top1, top3 = evaluate(model, val_loader, device)
        minutes = (time.time() - started) / 60
        history.append({"epoch": epoch, "train_loss": total / seen, "val_top1": top1, "val_top3": top3, "minutes": minutes})
        print(f"epoch {epoch}: loss {total / seen:.3f}, DVM val top-1 {top1:.1%}, top-3 {top3:.1%}, {minutes:.1f} min", flush=True)
        if top1 > best:
            best = top1
            out.parent.mkdir(exist_ok=True)
            torch.save({"state": model.state_dict(), "names": names, "epoch": epoch, "val_top1": top1, "args": vars(args)}, out)
        history_file = ROOT / "outputs" / f"{args.name}_history.json"
        history_file.parent.mkdir(exist_ok=True)
        history_file.write_text(json.dumps(history, indent=1), encoding="utf-8")
    print(f"best DVM val top-1 {best:.1%}, saved {out}", flush=True)


if __name__ == "__main__":
    main()
