from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.models.sql_models import Report

router = APIRouter(prefix="/map", tags=["Geospatial Map"])


@router.get("/reports")
def get_map_reports(
    status: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(Report)
    if status:
        q = q.filter(Report.status == status)
    if category:
        q = q.filter(Report.damage_category.ilike(f"%{category}%"))
    if severity:
        q = q.filter(Report.severity == severity)

    rows = q.order_by(Report.created_at.desc()).all()
    markers = [
        {
            "id": r.id,
            "report_code": r.report_code,
            "title": r.title,
            "damage_category": r.damage_category,
            "severity": r.severity,
            "status": r.status,
            "latitude": r.latitude,
            "longitude": r.longitude,
            "address": r.address,
            "ward": r.ward,
            "ai_confidence": r.ai_confidence,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]
    return {"count": len(markers), "markers": markers}

