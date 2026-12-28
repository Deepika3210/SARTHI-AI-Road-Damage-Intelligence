"""Pandas, NumPy, and Scikit-learn Data Engineering & Spatial Hotspot Pipeline."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
import json

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sqlalchemy.orm import Session

from backend.app.core.config import BASE_DIR
from backend.app.db.mongodb import mongo_store
from backend.app.models.sql_models import Report

CATEGORY_MAP = {
    "d00": "D00 - Longitudinal Crack",
    "d00 - longitudinal crack": "D00 - Longitudinal Crack",
    "longitudinal crack": "D00 - Longitudinal Crack",
    "d10": "D10 - Transverse Crack",
    "d10 - transverse crack": "D10 - Transverse Crack",
    "transverse crack": "D10 - Transverse Crack",
    "d20": "D20 - Alligator Crack",
    "d20 - alligator crack": "D20 - Alligator Crack",
    "alligator crack": "D20 - Alligator Crack",
    "d40": "D40 - Pothole",
    "d40 - pothole": "D40 - Pothole",
    "pothole": "D40 - Pothole",
}


def standardize_category(value: Any) -> str:
    if not value:
        return "Unclassified"
    key = str(value).strip().lower()
    return CATEGORY_MAP.get(key, str(value).strip())


def run_etl_pipeline(db: Session) -> Dict[str, Any]:
    """Extract reports, dataset annotations & MongoDB metadata; clean & transform with Pandas/NumPy; persist summary."""
    # 1. EXTRACT from SQL (PostgreSQL / SQLite fallback)
    rows = db.query(Report).all()
    raw_records: List[Dict[str, Any]] = [
        {
            "id": r.id,
            "report_code": r.report_code,
            "damage_category": r.damage_category,
            "severity": r.severity,
            "status": r.status,
            "latitude": r.latitude,
            "longitude": r.longitude,
            "ward": r.ward or "Unspecified Ward",
            "ai_confidence": r.ai_confidence,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]

    # Extract MongoDB AI detections
    mongo_detections = mongo_store.list_detections(limit=500)

    # Extract dataset label stats if present
    dataset_labels_count = 0
    for split in ("train", "validation", "test"):
        lbl_dir = BASE_DIR / "datasets" / split / "labels"
        if lbl_dir.exists():
            dataset_labels_count += len(list(lbl_dir.glob("*.txt")))

    df = pd.DataFrame(raw_records)
    extracted_count = len(df)

    if df.empty:
        summary = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "extracted_reports": 0,
            "cleaned_reports": 0,
            "dropped_invalid_coordinates": 0,
            "mongo_detection_records": len(mongo_detections),
            "dataset_label_files": dataset_labels_count,
            "mean_ai_confidence": None,
            "output_file": None,
        }
        return summary

    # 2. TRANSFORM with Pandas & NumPy
    df["damage_category"] = df["damage_category"].apply(standardize_category)
    df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")

    valid_coords = (
        df["latitude"].notna()
        & df["longitude"].notna()
        & (df["latitude"].between(-90.0, 90.0))
        & (df["longitude"].between(-180.0, 180.0))
    )
    dropped_invalid = int((~valid_coords).sum())
    clean_df = df.loc[valid_coords].copy()

    clean_df["severity_score"] = clean_df["severity"].map(
        {"Low": 1, "Medium": 2, "High": 3, "Critical": 4}
    ).fillna(2)

    conf_vals = pd.to_numeric(clean_df["ai_confidence"], errors="coerce").dropna()
    mean_conf = round(float(np.mean(conf_vals)), 4) if len(conf_vals) > 0 else None

    # 3. LOAD cleaned dataset snapshot and summary
    out_dir = BASE_DIR / "reports" / "generated"
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "cleaned_reports_etl.csv"
    clean_df.to_csv(csv_path, index=False)

    summary = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "extracted_reports": int(extracted_count),
        "cleaned_reports": int(len(clean_df)),
        "dropped_invalid_coordinates": dropped_invalid,
        "mongo_detection_records": len(mongo_detections),
        "dataset_label_files": dataset_labels_count,
        "mean_ai_confidence": mean_conf,
        "mean_severity_score": round(float(np.mean(clean_df["severity_score"])), 2),
        "category_counts": clean_df["damage_category"].value_counts().to_dict(),
        "status_counts": clean_df["status"].value_counts().to_dict(),
        "output_file": csv_path.relative_to(BASE_DIR).as_posix(),
    }

    summary_path = out_dir / "etl_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def cluster_report_hotspots(db: Session, n_clusters: int = 3) -> Dict[str, Any]:
    """Use Scikit-learn KMeans to identify geographic road damage hotspots."""
    rows = db.query(Report).all()
    coords = []
    meta = []
    for r in rows:
        if r.latitude is not None and r.longitude is not None:
            coords.append([float(r.latitude), float(r.longitude)])
            meta.append({"id": r.id, "report_code": r.report_code, "severity": r.severity, "ward": r.ward})

    if len(coords) < 2:
        return {
            "algorithm": "KMeans (Scikit-learn)",
            "clusters": [],
            "total_points": len(coords),
            "note": "At least 2 geolocated reports are required for spatial clustering.",
        }

    k = min(max(1, n_clusters), len(coords))
    X = np.array(coords, dtype=np.float64)
    model = KMeans(n_clusters=k, n_init=10, random_state=42)
    labels = model.fit_predict(X)
    centers = model.cluster_centers_

    clusters = []
    for cid in range(k):
        member_indices = np.where(labels == cid)[0]
        members = [meta[int(idx)] for idx in member_indices]
        high_crit = sum(1 for m in members if m["severity"] in ("High", "Critical"))
        clusters.append(
            {
                "cluster_id": int(cid),
                "center_lat": round(float(centers[cid][0]), 6),
                "center_lng": round(float(centers[cid][1]), 6),
                "report_count": int(len(members)),
                "high_or_critical_count": int(high_crit),
                "sample_wards": sorted({m["ward"] for m in members if m.get("ward")})[:3],
            }
        )

    clusters.sort(key=lambda c: c["report_count"], reverse=True)
    return {
        "algorithm": "KMeans (Scikit-learn)",
        "clusters": clusters,
        "total_points": len(coords),
        "inertia": round(float(model.inertia_), 6),
    }

