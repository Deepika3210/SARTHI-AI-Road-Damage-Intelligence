from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from backend.app.api.routes.analytics import compute_analytics_summary
from backend.app.api.routes.reports import _serialize_report
from backend.app.core.security import get_current_user, require_municipal
from backend.app.db.session import get_db
from backend.app.models.sql_models import MunicipalNote, Report, User
from backend.app.services.pdf_service import pdf_service

router = APIRouter(prefix="/pdf", tags=["PDF Generation"])


@router.get("/report/{report_id}")
def download_report_pdf(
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

    serialized = _serialize_report(report, include_internal_notes=(current_user.role == "municipal")).model_dump()
    pdf_path = pdf_service.generate_report_pdf(serialized)
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=pdf_path.name,
    )


@router.get("/analytics")
def download_analytics_pdf(
    municipal_user: User = Depends(require_municipal),
    db: Session = Depends(get_db),
):
    summary = compute_analytics_summary(db)
    pdf_path = pdf_service.generate_analytics_pdf(summary)
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=pdf_path.name,
    )

