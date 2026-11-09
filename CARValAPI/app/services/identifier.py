"""Photo to model line: find the car, crop to it, run the classifier. ONNX on the CPU, so the API needs no PyTorch."""
import json
import sys
import threading
from io import BytesIO
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps, UnidentifiedImageError

_CNN_DIR = Path(__file__).resolve().parents[3] / "CARValCNN"
if str(_CNN_DIR / "src") not in sys.path:
    sys.path.insert(0, str(_CNN_DIR / "src"))

from car_crop import DETECT_SIZE, crop_to_car, pick_box  # noqa: E402

# Which trained classifier the API serves; export others with CARValCNN/src/export_onnx.py
ACTIVE_CNN = "full_v1"
IMAGE_SIZE = 300
MEAN = np.array((0.485, 0.456, 0.406), dtype=np.float32)
STD = np.array((0.229, 0.224, 0.225), dtype=np.float32)
# below this the first guess is shown as a question. On full_v1's dev photos, guesses at 80%+ were right 98% of the time, 50-80% only 67%.
SURE_ABOVE = 0.8

_lock = threading.Lock()
_sessions = None


def _load():
    """Loaded on the first photo, so the price endpoints start as fast as before."""
    global _sessions
    with _lock:
        if _sessions is None:
            options = ort.SessionOptions()
            options.intra_op_num_threads = 4
            models = _CNN_DIR / "models"
            _sessions = (
                ort.InferenceSession(str(models / "car_detector.onnx"), options, providers=["CPUExecutionProvider"]),
                ort.InferenceSession(str(models / f"{ACTIVE_CNN}.onnx"), options, providers=["CPUExecutionProvider"]),
                json.loads((models / f"{ACTIVE_CNN}.classes.json").read_text(encoding="utf-8")),
            )
    return _sessions


def _find_car(detector, image):
    scale = min(1.0, DETECT_SIZE / max(image.size))
    small = image.resize((int(image.width * scale), int(image.height * scale)))
    tensor = np.asarray(small, dtype=np.float32).transpose(2, 0, 1) / 255
    boxes, labels, scores = detector.run(None, {"image": tensor})
    box = pick_box(boxes.tolist(), labels.tolist(), scores.tolist(), small.width, small.height)
    return [c / scale for c in box] if box else None


def identify_photo(data):
    """The three likeliest model lines for a photo, or found_car=False. Raises ValueError if it isn't an image."""
    try:
        image = ImageOps.exif_transpose(Image.open(BytesIO(data))).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as e:
        raise ValueError("not a readable image") from e

    detector, classifier, names = _load()
    box = _find_car(detector, image)
    if box is None:
        return {"found_car": False, "sure": False, "candidates": []}

    crop = crop_to_car(image, box).resize((IMAGE_SIZE, IMAGE_SIZE), Image.BILINEAR)
    tensor = ((np.asarray(crop, dtype=np.float32) / 255 - MEAN) / STD).transpose(2, 0, 1)[None]
    logits = classifier.run(None, {"image": tensor})[0][0]
    probs = np.exp(logits - logits.max())
    probs /= probs.sum()

    top = np.argsort(-probs)[:3]
    candidates = []
    for i in top:
        make, line = names[int(i)].split("|")
        candidates.append({"make": make, "model": line, "confidence": round(float(probs[i]), 4)})
    return {"found_car": True, "sure": candidates[0]["confidence"] >= SURE_ABOVE, "candidates": candidates}
