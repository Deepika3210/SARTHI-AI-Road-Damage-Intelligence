"""Download and verify the real RDD2022 dataset (India subset).

Supports:
1. --source huggingface (default): Downloads real RDD2022 India images & YOLO labels
   from the public Hugging Face mirror (dronefreak/RDD2022), verifies image/label
   integrity, populates datasets/train, datasets/validation, datasets/test, and
   writes dataset_statistics.json + DATASET_REPORT.md.
2. --source figshare: Attempts download from official Figshare/CRDDC2022 archive URLs
   for full Pascal VOC XML extraction (if blocked by Figshare WAF, reports clearly).
"""

import argparse
import hashlib
import json
import random
import shutil
import sys
import zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import requests

ROOT_DIR = Path(__file__).resolve().parents[1]
DATASETS_DIR = ROOT_DIR / "datasets"
RAW_DIR = DATASETS_DIR / "raw"

HF_API_BASE = "https://huggingface.co/api/datasets/dronefreak/RDD2022/tree/main"
HF_RESOLVE_BASE = "https://huggingface.co/datasets/dronefreak/RDD2022/resolve/main"

FIGSHARE_ARTICLE_ID = "21431547"
FIGSHARE_API_URL = f"https://api.figshare.com/v2/articles/{FIGSHARE_ARTICLE_ID}"
CRDDC_COUNTRY_URLS: Dict[str, str] = {
    "India": "https://bigdatacup.s3.ap-northeast-1.amazonaws.com/2022/CRDDC2022/RDD2022/Country_Specific_Data_CRDDC2022/RDD2022_India.zip",
}

CLASS_NAMES: Dict[int, str] = {
    0: "D00 - Longitudinal Crack",
    1: "D10 - Transverse Crack",
    2: "D20 - Alligator Crack",
    3: "D40 - Pothole",
}


def download_hf_pair(img_rel_path: str, raw_img_dir: Path, raw_lbl_dir: Path) -> Optional[Tuple[str, Path, Path, List[int]]]:
    """Download one India image and its corresponding YOLO label file from Hugging Face."""
    img_name = Path(img_rel_path).name
    stem = Path(img_rel_path).stem
    # img_rel_path looks like data/images/train/shard_002/India_000001.jpg
    lbl_rel_path = img_rel_path.replace("data/images/", "data/labels/").rsplit(".", 1)[0] + ".txt"

    img_dest = raw_img_dir / img_name
    lbl_dest = raw_lbl_dir / f"{stem}.txt"

    try:
        if not img_dest.exists() or img_dest.stat().st_size == 0:
            r_img = requests.get(f"{HF_RESOLVE_BASE}/{img_rel_path}", timeout=30)
            r_img.raise_for_status()
            img_dest.write_bytes(r_img.content)

        if not lbl_dest.exists():
            r_lbl = requests.get(f"{HF_RESOLVE_BASE}/{lbl_rel_path}", timeout=30)
            if r_lbl.status_code == 404:
                return None
            r_lbl.raise_for_status()
            lbl_dest.write_text(r_lbl.text, encoding="utf-8")

        # Validate image readability with OpenCV
        img = cv2.imread(str(img_dest))
        if img is None or img.size == 0:
            img_dest.unlink(missing_ok=True)
            return None

        # Validate YOLO label lines
        classes_found: List[int] = []
        valid_lines: List[str] = []
        for line in lbl_dest.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split()
            if len(parts) != 5:
                continue
            cls_id = int(float(parts[0]))
            vals = [float(x) for x in parts[1:]]
            if cls_id in CLASS_NAMES and all(0.0 <= v <= 1.0 for v in vals):
                classes_found.append(cls_id)
                valid_lines.append(f"{cls_id} {vals[0]:.6f} {vals[1]:.6f} {vals[2]:.6f} {vals[3]:.6f}")

        if not valid_lines:
            return None
        lbl_dest.write_text("\n".join(valid_lines) + "\n", encoding="utf-8")
        return (stem, img_dest, lbl_dest, classes_found)
    except Exception:
        return None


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


def download_from_huggingface(subset: str = "India", limit: int = 150, seed: int = 42) -> int:
    print(f"[INFO] Querying Hugging Face RDD2022 mirror for '{subset}' subset...")
    shards = requests.get(f"{HF_API_BASE}/data/images/train", timeout=20)
    shards.raise_for_status()

    candidate_paths: List[str] = []
    prefix = f"{subset}_"
    for shard in shards.json():
        shard_path = shard["path"]
        items_resp = requests.get(f"{HF_API_BASE}/{shard_path}", timeout=20)
        if not items_resp.ok:
            continue
        for item in items_resp.json():
            p = item.get("path", "")
            if Path(p).name.startswith(prefix) and p.lower().endswith((".jpg", ".jpeg", ".png")):
                candidate_paths.append(p)
        if limit > 0 and len(candidate_paths) >= limit * 2:
            break

    if not candidate_paths:
        raise RuntimeError(f"No images found for subset '{subset}' in Hugging Face RDD2022 mirror.")

    random.Random(seed).shuffle(candidate_paths)
    if limit > 0:
        # Fetch extra candidates in case some have empty labels
        selected_candidates = candidate_paths[: int(limit * 1.4)]
    else:
        selected_candidates = candidate_paths

    raw_img_dir = RAW_DIR / subset / "images"
    raw_lbl_dir = RAW_DIR / subset / "labels"
    raw_img_dir.mkdir(parents=True, exist_ok=True)
    raw_lbl_dir.mkdir(parents=True, exist_ok=True)

    print(f"[INFO] Downloading and validating up to {limit or len(selected_candidates)} real {subset} image-label pairs...")
    valid_pairs: List[Tuple[str, Path, Path, List[int]]] = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(download_hf_pair, p, raw_img_dir, raw_lbl_dir) for p in selected_candidates]
        for fut in as_completed(futures):
            res = fut.result()
            if res is not None:
                valid_pairs.append(res)
                if limit > 0 and len(valid_pairs) >= limit:
                    break

    if not valid_pairs:
        raise RuntimeError("Failed to download any valid image-label pairs.")

    valid_pairs.sort(key=lambda x: x[0])
    random.Random(seed).shuffle(valid_pairs)
    n = len(valid_pairs)
    n_train = max(1, int(n * 0.7))
    n_val = max(1, int(n * 0.2))
    splits = {
        "train": valid_pairs[:n_train],
        "validation": valid_pairs[n_train : n_train + n_val],
        "test": valid_pairs[n_train + n_val :],
    }

    for split_name in ("train", "validation", "test"):
        for sub in ("images", "labels"):
            d = DATASETS_DIR / split_name / sub
            d.mkdir(parents=True, exist_ok=True)
            for item in d.iterdir():
                if item.is_file() and item.name != ".gitkeep":
                    item.unlink()

    class_counter: Counter = Counter()
    split_counts: Dict[str, int] = {}
    for split_name, items in splits.items():
        for stem, src_img, src_lbl, classes_found in items:
            shutil.copy2(src_img, DATASETS_DIR / split_name / "images" / src_img.name)
            shutil.copy2(src_lbl, DATASETS_DIR / split_name / "labels" / src_lbl.name)
            for c in classes_found:
                class_counter[CLASS_NAMES[c]] += 1
        split_counts[split_name] = len(items)

    write_data_yaml()

    stats = {
        "source": "RDD2022 (Hugging Face mirror dronefreak/RDD2022, original CRDDC2022 dataset)",
        "official_figshare_ref": "https://figshare.com/articles/dataset/RDD2022_-_The_multi-national_Road_Damage_Dataset_released_through_CRDDC_2022/21431547",
        "subset": subset,
        "valid_annotated_images_used": len(valid_pairs),
        "split_counts": split_counts,
        "bounding_boxes_by_class": dict(class_counter),
    }
    (DATASETS_DIR / "dataset_statistics.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")

    md_lines = [
        "# RDD2022 Dataset Download & Statistics Report",
        "",
        f"- **Subset**: {subset}",
        "- **Source**: Real RDD2022 images & labels (CRDDC2022 / dronefreak/RDD2022)",
        f"- **Annotated Images Verified**: {len(valid_pairs)}",
        f"- **Train Split**: {split_counts['train']}",
        f"- **Validation Split**: {split_counts['validation']}",
        f"- **Test Split**: {split_counts['test']}",
        "",
        "## Bounding Boxes by Category",
    ]
    for k, v in class_counter.items():
        md_lines.append(f"- {k}: {v}")
    (DATASETS_DIR / "DATASET_REPORT.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print("[SUCCESS] Downloaded, validated, and split real RDD2022 subset:")
    print(json.dumps(stats, indent=2))
    return 0


def download_from_figshare_or_crddc(subset: str = "India") -> int:
    url = CRDDC_COUNTRY_URLS.get(subset)
    if not url:
        resp = requests.get(FIGSHARE_API_URL, timeout=20)
        resp.raise_for_status()
        files = resp.json().get("files", [])
        url = next((f["download_url"] for f in files if f["name"].endswith(".zip")), None)
    if not url:
        raise RuntimeError("Could not resolve Figshare archive URL.")

    dest = RAW_DIR / f"RDD2022_{subset}.zip"
    dest.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        with dest.open("wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)

    with zipfile.ZipFile(dest, "r") as zf:
        bad = zf.testzip()
        if bad:
            raise RuntimeError(f"Corrupted ZIP entry: {bad}")
        zf.extractall(RAW_DIR)
    print(f"[SUCCESS] Extracted {dest} into {RAW_DIR}. Run scripts/convert_voc_to_yolo.py next.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Download RDD2022 dataset (India subset)")
    parser.add_argument("--subset", default="India", help="Country subset (default: India)")
    parser.add_argument("--source", default="huggingface", choices=["huggingface", "figshare"])
    parser.add_argument("--limit", type=int, default=150, help="Max images for manageable local setup (0 = all)")
    args = parser.parse_args()

    try:
        if args.source == "huggingface":
            return download_from_huggingface(subset=args.subset, limit=args.limit)
        return download_from_figshare_or_crddc(subset=args.subset)
    except Exception as exc:
        print(f"[ERROR] RDD2022 download failed: {exc}", file=sys.stderr)
        print("[HINT] Retry with: python scripts/download_rdd2022.py --subset India --source huggingface", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
