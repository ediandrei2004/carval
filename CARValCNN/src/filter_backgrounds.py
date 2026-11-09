"""List the background scenes that have no big vehicle in them, so a pasted car is the only car that matters.

python src/filter_backgrounds.py [folder [max brightness]]   writes clean.txt in data/backgrounds (or the folder given); photos stay on disk
"""
import sys
from pathlib import Path

import torch
from PIL import Image
from torchvision.models.detection import FasterRCNN_ResNet50_FPN_V2_Weights, fasterrcnn_resnet50_fpn_v2
from torchvision.transforms.functional import to_tensor

sys.path.insert(0, str(Path(__file__).resolve().parent))
from line_data import BACKGROUNDS

# COCO classes: car, motorcycle, bus, truck
VEHICLES = {3, 4, 6, 8}
MIN_SCORE = 0.4
# small cars far away are normal in a street; a larger one could be mistaken for the subject
MAX_SHARE = 0.03


@torch.no_grad()
def main():
    device = "cuda"
    detector = fasterrcnn_resnet50_fpn_v2(weights=FasterRCNN_ResNet50_FPN_V2_Weights.COCO_V1).to(device).eval()
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else BACKGROUNDS
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0  # for night scenes: the brightest a photo may be on average, 0 to 1
    clean, photos = [], sorted(folder.glob("*.jpg"))
    for photo in photos:
        image = Image.open(photo).convert("RGB")
        image.thumbnail((800, 800))
        out = detector([to_tensor(image).to(device)])[0]
        area = image.width * image.height
        biggest = max(((b[2] - b[0]) * (b[3] - b[1]) / area for b, l, s in zip(out["boxes"].tolist(), out["labels"].tolist(), out["scores"].tolist())
                       if l in VEHICLES and s >= MIN_SCORE), default=0.0)
        if biggest <= MAX_SHARE and to_tensor(image).mean().item() <= limit:
            clean.append(photo.name)
    (folder / "clean.txt").write_text("\n".join(clean) + "\n", encoding="utf-8")
    print(f"{len(clean)} of {len(photos)} scenes have no big vehicle")


if __name__ == "__main__":
    main()
