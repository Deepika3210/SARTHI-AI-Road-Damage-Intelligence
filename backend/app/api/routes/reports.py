from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from backend.app.core.security import get_current_user, require_municipal
from backend.app.db.mongodb import mongo_store
from backend.app.db.session import get_db
from backend.app.models.sql_models import (
    MunicipalNote,
    Report,
    ReportImage,
    ReportStatusHistory,
    User,
)
from backend.app.schemas.report import (
    ALLOWED_SEVERITIES,
    ALLOWED_STATUSES,
    MunicipalNoteCreate,
    MunicipalNoteOut,
    ReportCreate,
    ReportImageOut,
    ReportOut,
    ReportStatusUpdate,
    StatusHistoryOut,
)
from backend.app.services.yolo_service import yolo_service

router = APIRouter(prefix="/reports", tags=["Road Damage Reports"])


def _serialize_report(report: Report, include_internal_notes: bool = False) -> ReportOut:
    images_out: List[ReportImageOut] = []
    for img in report.images:
        fp = img.file_path.replace("\\", "/")
        url = "/" + fp.lstrip("/") if not fp.startswith(("http://", "https://", "/")) else fp
        images_out.append(
            ReportImageOut(
                id=img.id,
                image_type=img.image_type,
                file_path=img.file_path,
                url=url,
                storage_provider=img.storage_provider,
                file_size=img.file_size,
                mime_type=img.mime_type,
                created_at=img.created_at,
            )
        )

    notes_out: List[MunicipalNoteOut] = []
    for n in report.municipal_notes:
        if n.is_internal and not include_internal_notes:
            continue
        notes_out.append(
            MunicipalNoteOut(
                id=n.id,
                author_id=n.author_id,
                author_name=n.author.full_name if n.author else None,
                note=n.note,
                is_internal=n.is_internal,
                created_at=n.created_at,
            )
        )

    ai_meta = mongo_store.get_detection(report.ai_prediction_id) if report.ai_prediction_id else None

    return ReportOut(
        id=report.id,
        report_code=report.report_code,
        citizen_id=report.citizen_id,
        citizen_name=report.citizen.full_name if report.citizen else None,
        title=report.title,
        description=report.description,
        damage_category=report.damage_category,
        severity=report.severity,
        status=report.status,
        latitude=report.latitude,
        longitude=report.longitude,
        address=report.address,
        ward=report.ward,
        ai_confidence=report.ai_confidence,
        ai_model_used=report.ai_model_used,
        ai_prediction_id=report.ai_prediction_id,
        created_at=report.created_at,
        updated_at=report.updated_at,
        images=images_out,
        status_history=[StatusHistoryOut.model_validate(h) for h in report.status_history],
        municipal_notes=notes_out,
        ai_metadata=ai_meta,
    )


def _generate_report_code() -> str:
    return f"SRT-2026-{uuid.uuid4().hex[:6].upper()}"


@router.post("", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
def create_report(
    payload: ReportCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.severity not in ALLOWED_SEVERITIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid severity. Allowed values: {ALLOWED_SEVERITIES}",
        )

    ai_confidence = None
    ai_model_used = None
    det_meta = None
    if payload.detection_id:
        det_meta = mongo_store.get_detection(payload.detection_id)
        if det_meta:
            ai_confidence = det_meta.get("max_confidence")
            ai_model_used = f"{det_meta.get('model_name')} ({det_meta.get('model_status')})"

    report = Report(
        report_code=_generate_report_code(),
        citizen_id=current_user.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        damage_category=payload.damage_category,
        severity=payload.severity,
        status="Pending",
        latitude=payload.latitude,
        longitude=payload.longitude,
        address=payload.address,
        ward=payload.ward,
        ai_confidence=ai_confidence,
        ai_model_used=ai_model_used,
        ai_prediction_id=payload.detection_id,
    )
    db.add(report)
    db.flush()

    if det_meta:
        if det_meta.get("raw_image_path"):
            db.add(
                ReportImage(
                    report_id=report.id,
                    image_type="raw",
                    file_path=det_meta["raw_image_path"],
                    storage_provider="local",
                    mime_type="image/jpeg",
                )
            )
        if det_meta.get("annotated_image_path"):
            db.add(
                ReportImage(
                    report_id=report.id,
                    image_type="annotated",
                    file_path=det_meta["annotated_image_path"],
                    storage_provider="local",
                    mime_type="image/jpeg",
                )
            )
        mongo_store.link_detection_to_report(payload.detection_id, report.id)

    db.add(
        ReportStatusHistory(
            report_id=report.id,
            old_status=None,
            new_status="Pending",
            changed_by=current_user.id,
            comment="Report submitted via SARTHI AI portal.",
        )
    )
    db.commit()

    created = (
        db.query(Report)
        .options(
            joinedload(Report.citizen),
            joinedload(Report.images),
            joinedload(Report.status_history),
            joinedload(Report.municipal_notes).joinedload(MunicipalNote.author),
        )
        .filter(Report.id == report.id)
        .first()
    )
    return _serialize_report(created, include_internal_notes=(current_user.role == "municipal"))


@router.post("/with-image", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
async def create_report_with_image(
    title: str = Form(...),
    description: str = Form(...),
    damage_category: str = Form("Unclassified"),
    severity: str = Form("Medium"),
    latitude: float = Form(...),
    longitude: float = Form(...),
    address: Optional[str] = Form(None),
    ward: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    detection_id = None
    if file is not None:
        raw_bytes = await file.read()
        try:
            det = yolo_service.detect(raw_bytes, file.filename or "report.jpg")
            detection_id = det["detection_id"]
            if damage_category == "Unclassified" and det.get("primary_category") != "Unclassified":
                damage_category = det["primary_category"]
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    payload = ReportCreate(
        title=title,
        description=description,
        damage_category=damage_category,
        severity=severity,
        latitude=latitude,
        longitude=longitude,
        address=address,
        ward=ward,
        detection_id=detection_id,
    )
    return create_report(payload=payload, current_user=current_user, db=db)


@router.get("/my", response_model=List[ReportOut])
def list_my_reports(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = (
        db.query(Report)
        .options(
            joinedload(Report.citizen),
            joinedload(Report.images),
            joinedload(Report.status_history),
            joinedload(Report.municipal_notes).joinedload(MunicipalNote.author),
        )
        .filter(Report.citizen_id == current_user.id)
    )
    if status_filter:
        q = q.filter(Report.status == status_filter)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Report.title.ilike(term),
                Report.report_code.ilike(term),
                Report.address.ilike(term),
                Report.damage_category.ilike(term),
            )
        )
    items = q.order_by(Report.created_at.desc()).all()
    return [_serialize_report(r, include_internal_notes=False) for r in items]


@router.get("", response_model=List[ReportOut])
def list_reports(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    category: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Report).options(
        joinedload(Report.citizen),
        joinedload(Report.images),
        joinedload(Report.status_history),
        joinedload(Report.municipal_notes).joinedload(MunicipalNote.author),
    )
    if status_filter:
        q = q.filter(Report.status == status_filter)
    if category:
        q = q.filter(Report.damage_category.ilike(f"%{category}%"))
    if severity:
        q = q.filter(Report.severity == severity)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Report.title.ilike(term),
                Report.report_code.ilike(term),
                Report.address.ilike(term),
                Report.ward.ilike(term),
                Report.description.ilike(term),
            )
        )
    items = q.order_by(Report.created_at.desc()).limit(limit).all()
    is_muni = current_user.role == "municipal"
    return [_serialize_report(r, include_internal_notes=is_muni) for r in items]


@router.get("/{report_id}", response_model=ReportOut)
def get_report_detail(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = (
        db.query(Report)
        .options(
            joinedload(Report.citizen),
            joinedload(Report.images),
            joinedload(Report.status_history),
            joinedload(Report.municipal_notes).joinedload(MunicipalNote.author),
        )
        .filter(Report.id == report_id)
        .first()
    )
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

    return _serialize_report(report, include_internal_notes=(current_user.role == "municipal"))


@router.patch("/{report_id}/status", response_model=ReportOut)
def update_report_status(
    report_id: int,
    payload: ReportStatusUpdate,
    municipal_user: User = Depends(require_municipal),
    db: Session = Depends(get_db),
):
    if payload.status not in ALLOWED_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status. Allowed: {ALLOWED_STATUSES}",
        )

    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

    old_status = report.status
    report.status = payload.status
    db.add(
        ReportStatusHistory(
            report_id=report.id,
            old_status=old_status,
            new_status=payload.status,
            changed_by=municipal_user.id,
            comment=payload.comment or f"Updated from {old_status} to {payload.status}",
        )
    )
    db.commit()
    return get_report_detail(report_id=report_id, current_user=municipal_user, db=db)


@router.post("/{report_id}/notes", response_model=ReportOut)
def add_municipal_note(
    report_id: int,
    payload: MunicipalNoteCreate,
    municipal_user: User = Depends(require_municipal),
    db: Session = Depends(get_db),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

    db.add(
        MunicipalNote(
            report_id=report.id,
            author_id=municipal_user.id,
            note=payload.note.strip(),
            is_internal=payload.is_internal,
        )
    )
    db.commit()
    return get_report_detail(report_id=report_id, current_user=municipal_user, db=db)

