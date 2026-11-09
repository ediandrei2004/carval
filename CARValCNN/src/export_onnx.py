"""Export a trained model and the car finder to ONNX, so the API can run them without PyTorch. CPU only.

python src/export_onnx.py rough_v1
Writes models/<name>.onnx, models/<name>.classes.json and models/car_detector.onnx (skipped if it exists).
"""
import json
import os
import sys
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = ""  # the GPU may be busy training, and the API runs on the CPU anyway

import torch
from torchvision.models.detection import FasterRCNN_ResNet50_FPN_V2_Weights, fasterrcnn_resnet50_fpn_v2

sys.path.insert(0, str(Path(__file__).resolve().parent))
from line_data import IMAGE_SIZE, ROOT
from train_line import build_model


def export_classifier(name):
    saved = torch.load(ROOT / "models" / f"{name}.pt", map_location="cpu", weights_only=False)
    model = build_model(len(saved["names"]), pretrained=False)
    model.load_state_dict(saved["state"])
    model.eval()
    out = ROOT / "models" / f"{name}.onnx"
    torch.onnx.export(model, (torch.zeros(1, 3, IMAGE_SIZE, IMAGE_SIZE),), out, input_names=["image"], output_names=["logits"],
                      dynamic_axes={"image": {0: "batch"}, "logits": {0: "batch"}}, opset_version=17, dynamo=False)
    (ROOT / "models" / f"{name}.classes.json").write_text(json.dumps(saved["names"], ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", out, flush=True)


def export_detector():
    out = ROOT / "models" / "car_detector.onnx"
    if out.exists():
        return
    model = fasterrcnn_resnet50_fpn_v2(weights=FasterRCNN_ResNet50_FPN_V2_Weights.COCO_V1).eval()
    torch.onnx.export(model, ([torch.rand(3, 600, 800)],), out, input_names=["image"], output_names=["boxes", "labels", "scores"],
                      dynamic_axes={"image": {1: "height", 2: "width"}, "boxes": {0: "n"}, "labels": {0: "n"}, "scores": {0: "n"}},
                      opset_version=17, dynamo=False)
    print("wrote", out, flush=True)


if __name__ == "__main__":
    export_classifier(sys.argv[1])
    export_detector()
