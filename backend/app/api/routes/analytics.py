from collections import Counter
from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.core.security import get_current_user, require_municipal
from backend.app.db.session import get_db
from backend.app.models.sql_models import Report, User
from data_pipeline.etl_pipeline import cluster_report_hotspots, run_etl_pipeline
from data_pipeline.spark_batch_job import run_spark_batch_analysis

router = APIRouter(prefix="/analytics", tags=["Analytics & Data Engineering"])


def compute_analytics_summary(db: Session) -> Dict[str, Any]:
    reports = db.query(Report).all()
    total = len(reports)

    cat_counter = Counter(r.damage_category for r in reports)
    sev_counter = Counter(r.severity for r in reports)
    status_counter = Counter(r.status for r in reports)
    loc_counter = Counter((r.ward or r.address or "Unspecified") for r in reports)
    month_counter = Counter(
        r.created_at.strftime("%Y-%m") if r.created_at else "Unknown"
        for r in reports
    )

    def to_list(counter: Counter) -> List[Dict[str, Any]]:
        return [{"name": k, "count": v} for k, v in counter.most_common()]

    monthly = [{"month": k, "count": month_counter[k]} for k in sorted(month_counter.keys())]
    hotspot_clusters = cluster_report_hotspots(db, n_clusters=3)

    pending_count = status_counter.get("Pending", 0) + status_counter.get("Under Review", 0)
    resolved_count = status_counter.get("Resolved", 0)
    in_progress_count = status_counter.get("In Progress", 0)
    critical_count = sev_counter.get("Critical", 0) + sev_counter.get("High", 0)

    return {
        "total_reports": total,
        "pending_reports": pending_count,
        "in_progress_reports": in_progress_count,
        "resolved_reports": resolved_count,
        "high_or_critical_reports": critical_count,
        "by_category": to_list(cat_counter),
        "by_severity": to_list(sev_counter),
        "by_status": to_list(status_counter),
        "by_location": to_list(loc_counter)[:10],
        "monthly_reports": monthly,
        "hotspot_clusters": hotspot_clusters,
    }


@router.get("/summary")
def get_analytics_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return compute_analytics_summary(db)


@router.post("/etl/run")
def trigger_etl_pipeline(
    municipal_user: User = Depends(require_municipal),
    db: Session = Depends(get_db),
):
    return run_etl_pipeline(db)


@router.post("/spark/run")
def trigger_spark_batch(
    municipal_user: User = Depends(require_municipal),
    db: Session = Depends(get_db),
):
    return run_spark_batch_analysis(db)

