# src/setup_dataset.py


import shutil
import scipy.io
from pathlib import Path


DEVKIT_DIR   = Path("C:/Users/Eduard/Desktop/nn/data/car_devkit/devkit")
TRAIN_DIR    = Path("C:/Users/Eduard/Desktop/nn/data/cars_train/cars_train")
OUTPUT_TRAIN = Path("C:/Users/Eduard/Desktop/nn/data/train")


def sanitize(name):
    """Remove characters that are invalid in folder names."""
    return name.replace("/", "-").replace("\\", "-").replace(":", "")

def organize_split(annos_path, src_dir, out_dir, class_names, split_name):
    annos = scipy.io.loadmat(annos_path)["annotations"][0]
    print(f"Organizing {len(annos)} {split_name} images...")

    for ann in annos:
        fname = str(ann["fname"][0])
        label = int(ann["class"][0][0]) - 1  # 1-indexed → 0-indexed
        cls   = sanitize(class_names[label])

        src  = src_dir / fname
        dest = out_dir / cls
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, dest / fname)

    print(f"Done! {split_name} images organized into: {out_dir}\n")


if __name__ == "__main__":
    
    meta        = scipy.io.loadmat(DEVKIT_DIR / "cars_meta.mat")
    class_names = [str(c[0]) for c in meta["class_names"][0]]
    print(f"Found {len(class_names)} classes.\n")

    
    organize_split(
        annos_path  = DEVKIT_DIR / "cars_train_annos.mat",
        src_dir     = TRAIN_DIR,
        out_dir     = OUTPUT_TRAIN,
        class_names = class_names,
        split_name  = "train",
    )

    print("Dataset ready! You can now run train.py.")