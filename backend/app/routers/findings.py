# app/routers/findings.py
# This is the Requirement Register, Obligation Log, Responsibility Matrix,
# Risk Log, Submittal Log, and Dependency Log -- filtered by category.
# AI findings do not become truth until a human clicks Accept. That's not
# bureaucracy, that's liability management.

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/api", tags=["findings"])


@router.get("/projects/{project_id}/findings", response_model=list[schemas.FindingOut])
def list_findings(
    project_id: str,
    category: Optional[str] = None,
    review_status: Optional[str] = None,
    document_id: Optional[str] = None,
    risk_level: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(models.Finding).filter(models.Finding.project_id == project_id)
    if category:
        q = q.filter(models.Finding.category == category)
    if review_status:
        q = q.filter(models.Finding.review_status == review_status)
    if document_id:
        q = q.filter(models.Finding.document_id == document_id)
    if risk_level:
        q = q.filter(models.Finding.risk_level == risk_level)
    return q.order_by(models.Finding.extracted_at.desc()).all()


@router.get("/findings/{finding_id}", response_model=schemas.FindingOut)
def get_finding(finding_id: str, db: Session = Depends(get_db)):
    f = db.query(models.Finding).filter(models.Finding.id == finding_id).first()
    if not f:
        raise HTTPException(404, "Finding not found.")
    return f


@router.patch("/findings/{finding_id}", response_model=schemas.FindingOut)
def update_finding(finding_id: str, payload: schemas.FindingReviewUpdate, db: Session = Depends(get_db)):
    f = db.query(models.Finding).filter(models.Finding.id == finding_id).first()
    if not f:
        raise HTTPException(404, "Finding not found.")

    updates = payload.model_dump(exclude_unset=True)
    valid_statuses = set(models.REVIEW_STATUSES)
    if "review_status" in updates and updates["review_status"] not in valid_statuses:
        raise HTTPException(400, f"review_status must be one of {sorted(valid_statuses)}")

    for field, value in updates.items():
        setattr(f, field, value)
    db.commit()
    db.refresh(f)
    return f


@router.delete("/findings/{finding_id}")
def delete_finding(finding_id: str, db: Session = Depends(get_db)):
    f = db.query(models.Finding).filter(models.Finding.id == finding_id).first()
    if not f:
        raise HTTPException(404, "Finding not found.")
    db.delete(f)
    db.commit()
    return {"status": "deleted"}


@router.get("/projects/{project_id}/conflicts", response_model=list[schemas.ConflictOut])
def list_conflicts(project_id: str, status: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(models.Conflict).filter(models.Conflict.project_id == project_id)
    if status:
        q = q.filter(models.Conflict.status == status)
    return q.order_by(models.Conflict.detected_at.desc()).all()


@router.patch("/conflicts/{conflict_id}", response_model=schemas.ConflictOut)
def update_conflict(conflict_id: str, payload: schemas.ConflictUpdate, db: Session = Depends(get_db)):
    c = db.query(models.Conflict).filter(models.Conflict.id == conflict_id).first()
    if not c:
        raise HTTPException(404, "Conflict not found.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(c, field, value)
    db.commit()
    db.refresh(c)
    return c
