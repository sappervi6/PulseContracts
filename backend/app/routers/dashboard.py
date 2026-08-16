# app/routers/dashboard.py
# The "what should the PM look at first" view. Critical findings sorted to
# the top, because nobody reads past item 5 on a Friday.

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/api", tags=["dashboard"])

_RISK_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "": 4}


@router.get("/projects/{project_id}/dashboard", response_model=schemas.DashboardOut)
def get_dashboard(project_id: str, db: Session = Depends(get_db)):
    docs = db.query(models.Document).filter(models.Document.project_id == project_id).all()
    findings = db.query(models.Finding).filter(models.Finding.project_id == project_id).all()
    conflicts_open = db.query(models.Conflict).filter(
        models.Conflict.project_id == project_id, models.Conflict.status == "open"
    ).count()

    def _count(cat):
        return sum(1 for f in findings if f.category == cat)

    critical = [f for f in findings if f.risk_level in ("critical", "high")
                or f.review_status == "human_review_required"]
    critical.sort(key=lambda f: (_RISK_ORDER.get(f.risk_level, 4), -f.confidence))

    return schemas.DashboardOut(
        documents_total=len(docs),
        documents_analyzed=sum(1 for d in docs if d.analysis_status in ("analyzed", "analyzed_with_errors")),
        findings_total=len(findings),
        obligations_total=_count("obligation"),
        risks_total=_count("risk"),
        scope_exposures_total=sum(1 for f in findings if f.risk_level in ("high", "critical")),
        dependencies_total=_count("dependency"),
        schedule_items_total=_count("schedule"),
        submittals_total=_count("submittal"),
        conflicts_open=conflicts_open,
        review_required=sum(1 for f in findings if f.review_status in ("ai_extracted", "human_review_required")),
        critical_findings=critical[:20],
    )
