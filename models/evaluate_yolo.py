"""Evaluate trained YOLO road damage model on validation/test splits."""

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_YAML = ROOT_DIR / "datasets" / "data.yaml"
DEFAULT_WEIGHTS = ROOT_DIR / "models" / "weights" / "best.pt"


def evaluate_model(weights_path: Path = DEFAULT_WEIGHTS, split: str = "val", imgsz: int = 640) -> int:
    if not weights_path.exists():
        print(
            f"[ERROR] Model weights not found at {weights_path}. Train the model first with models/train_yolo.py.",
            file=sys.stderr,
        )
        return 1

    from ultralytics import YOLO  # type: ignore

    model = YOLO(str(weights_path))
    metrics = model.val(data=str(DATA_YAML), split=split, imgsz=imgsz)

    report = {
        "weights": str(weights_path),
        "split": split,
        "mAP50": float(metrics.box.map50),
        "mAP50_95": float(metrics.box.map),
        "precision": float(metrics.box.mp),
        "recall": float(metrics.box.mr),
    }
    out_file = ROOT_DIR / "models" / "evaluation_metrics.json"
    out_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("[OK] Evaluation metrics:")
    print(json.dumps(report, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate YOLO road damage model")
    parser.add_argument("--weights", default=str(DEFAULT_WEIGHTS))
    parser.add_argument("--split", default="val", choices=["val", "test"])
    parser.add_argument("--imgsz", type=int, default=640)
    args = parser.parse_args()
    return evaluate_model(weights_path=Path(args.weights), split=args.split, imgsz=args.imgsz)


if __name__ == "__main__":
    raise SystemExit(main())

