"""Finding the car in a photo and cropping to it. Needs only Pillow, because the API imports this too."""
from PIL import Image, ImageFilter

# COCO classes the detector may call a car: car, bus, truck
VEHICLES = {3, 6, 8}
MIN_SCORE = 0.5
MARGIN = 1.1
DETECT_SIZE = 1024


def pick_box(boxes, labels, scores, w, h):
    """The biggest vehicle, preferring one near the middle of the frame. Takes plain lists."""
    best, best_value = None, 0.0
    for box, label, score in zip(boxes, labels, scores):
        if label not in VEHICLES or score < MIN_SCORE:
            continue
        x0, y0, x1, y1 = box
        off_centre = abs((x0 + x1) / 2 - w / 2) / w + abs((y0 + y1) / 2 - h / 2) / h
        value = (x1 - x0) * (y1 - y0) * (1 - 0.5 * off_centre)
        if value > best_value:
            best, best_value = box, value
    return best


def crop_to_car(image, box):
    """A square around the car with a little margin, like the framing of the training cut-outs."""
    w, h = image.size
    if box is None:
        side = min(w, h)
        return image.crop(((w - side) // 2, (h - side) // 2, (w + side) // 2, (h + side) // 2))
    x0, y0, x1, y1 = box
    side = int(max(x1 - x0, y1 - y0) * MARGIN)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    # shift the square back inside the photo; a side the photo is too small for stays centred on the photo
    left = int(min(max(cx - side / 2, 0), w - side) if side <= w else (w - side) / 2)
    top = int(min(max(cy - side / 2, 0), h - side) if side <= h else (h - side) / 2)
    part = image.crop((max(left, 0), max(top, 0), min(left + side, w), min(top + side, h)))
    if part.size == (side, side):
        return part
    # the part outside the photo gets the photo's own colours, blurred, because black bars look nothing like a scene
    canvas = part.resize((side, side), Image.BILINEAR).filter(ImageFilter.GaussianBlur(side / 12))
    canvas.paste(part, (max(-left, 0), max(-top, 0)))
    return canvas
