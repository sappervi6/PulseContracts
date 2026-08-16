# app/routers/documents.py
# Upload lands the file on disk and a DB row. Analysis is a separate,
# explicit trigger -- because you don't get to blame the AI for scope it
# extracted from a document you didn't mean to submit yet.

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.config import settings
from app.extraction_pipeline import run_document_analysis

router = APIRouter(prefix="/api", tags=["documents"])

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


@router.post("/projects/{project_id}/documents", response_model=schemas.DocumentOut)
async def upload_document(
    project_id: str,
    file: UploadFile = File(...),
    doc_type: str = Form("Unclassified"),
    classification: str = Form("Informational"),
    version: str = Form("1"),
    source_authority: str = Form("Unspecified"),
    db: Session = Depends(get_db),
):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(404, "Project not found.")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Unsupported file type '{ext}'. Bring me a PDF, DOCX, or TXT.")

    stored_name = f"{uuid.uuid4()}{ext}"
    stored_path = str(Path(settings.UPLOAD_DIR) / stored_name)
    content = await file.read()
    Path(stored_path).write_bytes(content)

    doc = models.Document(
        project_id=project_id,
        filename=file.filename,
        stored_path=stored_path,
        doc_type=doc_type,
        classification=classification,
        version=version,
        source_authority=source_authority,
        status="uploaded",
        analysis_status="not_started",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@router.get("/projects/{project_id}/documents", response_model=list[schemas.DocumentOut])
def list_documents(project_id: str, db: Session = Depends(get_db)):
    return db.query(models.Document).filter(models.Document.project_id == project_id) \
        .order_by(models.Document.upload_date.desc()).all()


@router.get("/documents/{document_id}", response_model=schemas.DocumentOut)
def get_document(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not doc:
        raise HTTPException(404, "Document not found.")
    return doc


@router.patch("/documents/{document_id}", response_model=schemas.DocumentOut)
def update_document(document_id: str, payload: schemas.DocumentUpdate, db: Session = Depends(get_db)):
    doc = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not doc:
        raise HTTPException(404, "Document not found.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(doc, field, value)
    db.commit()
    db.refresh(doc)
    return doc


@router.delete("/documents/{document_id}")
def delete_document(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not doc:
        raise HTTPException(404, "Document not found.")
    try:
        Path(doc.stored_path).unlink(missing_ok=True)
    except Exception:
        pass
    db.delete(doc)
    db.commit()
    return {"status": "deleted"}


@router.get("/documents/{document_id}/chunks", response_model=list[schemas.ChunkOut])
def get_document_chunks(document_id: str, db: Session = Depends(get_db)):
    doc = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not doc:
        raise HTTPException(404, "Document not found.")
    return db.query(models.DocumentChunk).filter(models.DocumentChunk.document_id == document_id) \
        .order_by(models.DocumentChunk.chunk_index).all()


@router.post("/documents/{document_id}/analyze")
def trigger_analysis(document_id: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    doc = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not doc:
        raise HTTPException(404, "Document not found.")
    if doc.analysis_status == "analyzing":
        raise HTTPException(409, "Already analyzing. Patience is a virtue you clearly don't have, but wait anyway.")

    doc.analysis_status = "queued"
    db.commit()
    background_tasks.add_task(run_document_analysis, document_id)
    return {"status": "queued", "document_id": document_id}
