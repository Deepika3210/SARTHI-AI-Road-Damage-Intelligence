"""Train Ultralytics YOLOv8 on the converted RDD2022 dataset."""

import argparse
import shutil
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_YAML = ROOT_DIR / "datasets" / "data.yaml"
WEIGHTS_DIR = ROOT_DIR / "models" / "weights"


def train_model(epochs: int = 20, imgsz: int = 640, batch: int = 16, base_model: str = "yolov8n.pt") -> int:
    train_imgs = list((ROOT_DIR / "datasets" / "train" / "images").glob("*"))
    train_imgs = [p for p in train_imgs if p.is_file() and p.name != ".gitkeep"]
    if not train_imgs:
        print(
            "[ERROR] No training images found in datasets/train/images. "
            "Run scripts/download_rdd2022.py and scripts/convert_voc_to_yolo.py first.",
            file=sys.stderr,
        )
        return 1

    from ultralytics import YOLO  # type: ignore

    print(f"[INFO] Starting YOLOv8 training on {len(train_imgs)} images (epochs={epochs}, imgsz={imgsz}, batch={batch})")
    model = YOLO(base_model)
    results = model.train(
        data=str(DATA_YAML),
        epochs=epochs,
        imgsz=imgsz,
        batch=batch,
        project=str(ROOT_DIR / "models" / "runs"),
        name="rdd2022_yolov8",
        exist_ok=True,
    )

    best_src = Path(results.save_dir) / "weights" / "best.pt"
    WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)
    if best_src.exists():
        dest = WEIGHTS_DIR / "best.pt"
        shutil.copy2(best_src, dest)
        print(f"[SUCCESS] Trained custom road damage weights saved to {dest}")
    else:
        print("[WARN] Training completed but best.pt was not found in save_dir.", file=sys.stderr)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Train YOLO on RDD2022")
    parser.add_argument("--epochs", type=int, default=15)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--base-model", default="yolov8n.pt")
    args = parser.parse_args()
    return train_model(epochs=args.epochs, imgsz=args.imgsz, batch=args.batch, base_model=args.base_model)


if __name__ == "__main__":
    raise SystemExit(main())

