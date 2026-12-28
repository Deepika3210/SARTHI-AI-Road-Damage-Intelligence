from typing import Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status

from backend.app.core.security import get_current_user
from backend.app.db.mongodb import mongo_store
from backend.app.models.sql_models import User
from backend.app.schemas.report import DetectionResponse
from backend.app.services.yolo_service import yolo_service

router = APIRouter(prefix="/detect", tags=["AI Road Damage Detection"])

ALLOWED_MIME_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp", "image/bmp"}


@router.get("/status")
def get_detection_model_status():
    return yolo_service.get_status()


@router.post("", response_model=DetectionResponse)
async def detect_road_damage(
    file: UploadFile = File(...),
    confidence: Optional[float] = Query(default=None, ge=0.05, le=0.95),
    current_user: User = Depends(get_current_user),
):
    if file.content_type and file.content_type.lower() not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{file.content_type}'. Upload JPG, PNG, WEBP, or BMP.",
        )

    content = await file.read()
    if len(content) > 15 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image size exceeds 15 MB limit.",
        )

    try:
        result = yolo_service.detect(
            image_bytes=content,
            filename=file.filename or "upload.jpg",
            conf_threshold=confidence,
        )
        return DetectionResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI detection processing failed: {exc}",
        )


@router.get("/recent")
def get_recent_detections(
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
):
    return {"items": mongo_store.list_detections(limit=limit)}

