from pathlib import Path
from fastapi import APIRouter

from backend.app.core.config import BASE_DIR, get_settings
from backend.app.db.mongodb import mongo_store
from backend.app.db.session import get_db_status
from backend.app.services.yolo_service import yolo_service

settings = get_settings()
router = APIRouter(tags=["System"])


def _dataset_summary():
    ds_dir = BASE_DIR / "datasets"
    counts = {}
    for split in ("train", "validation", "test"):
        img_dir = ds_dir / split / "images"
        lbl_dir = ds_dir / split / "labels"
        counts[split] = {
            "images": len([p for p in img_dir.glob("*") if p.is_file() and p.name != ".gitkeep"]) if img_dir.exists() else 0,
            "labels": len([p for p in lbl_dir.glob("*.txt") if p.is_file()]) if lbl_dir.exists() else 0,
        }
    stats_file = ds_dir / "dataset_statistics.json"
    return {
        "data_yaml_exists": (ds_dir / "data.yaml").exists(),
        "statistics_report_exists": stats_file.exists(),
        "splits": counts,
    }


@router.get("/health")
def health_check():
    db_status = get_db_status()
    return {
        "status": "ok" if db_status["healthy"] else "degraded",
        "app": settings.APP_NAME,
        "database": db_status,
        "mongodb": mongo_store.status(),
    }


@router.get("/api/v1/system/status")
def system_status():
    return {
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "database": get_db_status(),
        "mongodb": mongo_store.status(),
        "yolo": yolo_service.get_status(),
        "dataset": _dataset_summary(),
        "llm_configured": bool((settings.LLM_API_KEY or "").strip()),
        "storage_mode": settings.STORAGE_MODE,
    }

