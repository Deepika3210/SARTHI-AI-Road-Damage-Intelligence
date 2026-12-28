"""Convert RDD2022 Pascal VOC XML annotations into YOLO format and generate dataset statistics."""

import argparse
import json
import random
import shutil
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT_DIR = Path(__file__).resolve().parents[1]
DATASETS_DIR = ROOT_DIR / "datasets"
RAW_DIR = DATASETS_DIR / "raw"

CLASS_TO_ID: Dict[str, int] = {
    "D00": 0,
    "D10": 1,
    "D20": 2,
    "D40": 3,
}

CLASS_NAMES: Dict[int, str] = {
    0: "D00 - Longitudinal Crack",
    1: "D10 - Transverse Crack",
    2: "D20 - Alligator Crack",
    3: "D40 - Pothole",
}

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp"}


def locate_images_and_xmls(raw_root: Path) -> Tuple[Dict[str, Path], Dict[str, Path]]:
    images: Dict[str, Path] = {}
    xmls: Dict[str, Path] = {}

    for path in raw_root.rglob("*"):
        if not path.is_file():
            continue
        ext = path.suffix.lower()
        if ext in IMAGE_EXTS:
            # Prefer stem key combined with parent region if duplicate stems exist
            images[path.stem] = path
        elif ext == ".xml":
            xmls[path.stem] = path

    return images, xmls


def parse_voc_xml(xml_path: Path) -> Tuple[int, int, List[Tuple[int, float, float, float, float]], List[str]]:
    tree = ET.parse(xml_path)
    root = tree.getroot()

    size_node = root.find("size")
    if size_node is None:
        raise ValueError("Missing <size> element")
    width = int(float(size_node.findtext("width", "0")))
    height = int(float(size_node.findtext("height", "0")))
    if width <= 0 or height <= 0:
        raise ValueError(f"Invalid image dimensions in XML: {width}x{height}")

    yolo_boxes: List[Tuple[int, float, float, float, float]] = []
    ignored_labels: List[str] = []

    for obj in root.findall("object"):
        raw_name = (obj.findtext("name") or "").strip().upper()
        if raw_name not in CLASS_TO_ID:
            ignored_labels.append(raw_name)
            continue
        bnd = obj.find("bndbox")
        if bnd is None:
            continue
        xmin = max(0.0, float(bnd.findtext("xmin", "0")))
        ymin = max(0.0, float(bnd.findtext("ymin", "0")))
        xmax = min(float(width), float(bnd.findtext("xmax", "0")))
        ymax = min(float(height), float(bnd.findtext("ymax", "0")))

        if xmax <= xmin or ymax <= ymin:
            continue

        cx = ((xmin + xmax) / 2.0) / width
        cy = ((ymin + ymax) / 2.0) / height
        bw = (xmax - xmin) / width
        bh = (ymax - ymin) / height
        yolo_boxes.append((CLASS_TO_ID[raw_name], round(cx, 6), round(cy, 6), round(bw, 6), round(bh, 6)))

    return width, height, yolo_boxes, ignored_labels


def clear_split_dirs() -> None:
    for split in ("train", "validation", "test"):
        for sub in ("images", "labels"):
            d = DATASETS_DIR / split / sub
            d.mkdir(parents=True, exist_ok=True)
            for item in d.iterdir():
                if item.is_file() and item.name != ".gitkeep":
                    item.unlink()


def write_data_yaml() -> None:
    yaml_content = (
        f"path: {DATASETS_DIR.as_posix()}\n"
        "train: train/images\n"
        "val: validation/images\n"
        "test: test/images\n\n"
        "nc: 4\n"
        "names:\n"
        "  0: D00 - Longitudinal Crack\n"
        "  1: D10 - Transverse Crack\n"
        "  2: D20 - Alligator Crack\n"
        "  3: D40 - Pothole\n"
    )
    (DATASETS_DIR / "data.yaml").write_text(yaml_content, encoding="utf-8")


def convert_dataset(
    raw_root: Path = RAW_DIR,
    max_images: Optional[int] = None,
    seed: int = 42,
) -> Dict:
    images, xmls = locate_images_and_xmls(raw_root)
    print(f"[INFO] Found {len(images)} image files and {len(xmls)} XML files under {raw_root}")

    if not images:
        raise RuntimeError(
            f"No images found in {raw_root}. Run scripts/download_rdd2022.py first."
        )

    matched_stems = sorted(set(images.keys()) & set(xmls.keys()))
    images_without_xml = sorted(set(images.keys()) - set(xmls.keys()))
    xmls_without_image = sorted(set(xmls.keys()) - set(images.keys()))

    valid_pairs: List[Tuple[str, Path, List[Tuple[int, float, float, float, float]]]] = []
    invalid_xmls: List[Dict[str, str]] = []
    ignored_counter: Counter = Counter()
    class_counter: Counter = Counter()

    for stem in matched_stems:
        try:
            _, _, boxes, ignored = parse_voc_xml(xmls[stem])
            for ig in ignored:
                ignored_counter[ig] += 1
            if not boxes:
                # Preserve negative/unannotated samples or skip if desired; keep only annotated damage images for training clarity
                continue
            valid_pairs.append((stem, images[stem], boxes))
            for b in boxes:
                class_counter[CLASS_NAMES[b[0]]] += 1
        except Exception as exc:
            invalid_xmls.append({"stem": stem, "error": str(exc)})

    if not valid_pairs:
        raise RuntimeError("No valid annotated image-XML pairs found with D00/D10/D20/D40 labels.")

    random.Random(seed).shuffle(valid_pairs)
    if max_images and max_images > 0:
        valid_pairs = valid_pairs[:max_images]

    n = len(valid_pairs)
    n_train = int(n * 0.7)
    n_val = int(n * 0.2)
    splits = {
        "train": valid_pairs[:n_train],
        "validation": valid_pairs[n_train : n_train + n_val],
        "test": valid_pairs[n_train + n_val :],
    }

    clear_split_dirs()
    split_counts = {}
    for split_name, items in splits.items():
        img_out_dir = DATASETS_DIR / split_name / "images"
        lbl_out_dir = DATASETS_DIR / split_name / "labels"
        for stem, src_img, boxes in items:
            shutil.copy2(src_img, img_out_dir / src_img.name)
            lines = [f"{cls_id} {cx} {cy} {bw} {bh}" for cls_id, cx, cy, bw, bh in boxes]
            (lbl_out_dir / f"{stem}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        split_counts[split_name] = len(items)

    write_data_yaml()

    stats = {
        "raw_images_found": len(images),
        "raw_xmls_found": len(xmls),
        "matched_pairs": len(matched_stems),
        "images_missing_xml": len(images_without_xml),
        "xmls_missing_image": len(xmls_without_image),
        "invalid_annotations": len(invalid_xmls),
        "valid_annotated_images_used": len(valid_pairs),
        "split_counts": split_counts,
        "bounding_boxes_by_class": dict(class_counter),
        "ignored_other_labels": dict(ignored_counter),
        "invalid_annotation_samples": invalid_xmls[:20],
    }

    (DATASETS_DIR / "dataset_statistics.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")

    md_lines = [
        "# RDD2022 Dataset Conversion & Statistics Report",
        "",
        f"- **Raw Images Found**: {stats['raw_images_found']}",
        f"- **Raw XML Annotations Found**: {stats['raw_xmls_found']}",
        f"- **Matched Image-XML Pairs**: {stats['matched_pairs']}",
        f"- **Images Missing XML**: {stats['images_missing_xml']}",
        f"- **XMLs Missing Image**: {stats['xmls_missing_image']}",
        f"- **Invalid Annotations**: {stats['invalid_annotations']}",
        f"- **Annotated Images Exported to YOLO**: {stats['valid_annotated_images_used']}",
        "",
        "## Split Distribution",
        f"- Train: {split_counts['train']} images",
        f"- Validation: {split_counts['validation']} images",
        f"- Test: {split_counts['test']} images",
        "",
        "## Bounding Boxes by Category",
    ]
    for k, v in class_counter.items():
        md_lines.append(f"- {k}: {v}")
    (DATASETS_DIR / "DATASET_REPORT.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print("[OK] Conversion complete. Summary:")
    print(json.dumps(stats, indent=2))
    return stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert RDD2022 Pascal VOC XMLs to YOLO format")
    parser.add_argument("--raw-dir", default=str(RAW_DIR), help="Path to extracted raw dataset")
    parser.add_argument("--max-images", type=int, default=0, help="Optional cap on images to export (0 = all)")
    args = parser.parse_args()

    try:
        convert_dataset(raw_root=Path(args.raw_dir), max_images=args.max_images or None)
        return 0
    except Exception as exc:
        print(f"[ERROR] Dataset conversion failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

