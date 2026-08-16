# app/routers/assistant.py
# The assistant only gets to talk about what's actually in the documents.
# No general AV industry trivia, no vibes-based answers. If it's not in the
# text, the correct answer is "not available," not a confident guess.

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.llm_provider import get_provider, LLMError
from app.prompts import ASSISTANT_SYSTEM_PROMPT
from app.retrieval import score_chunks, score_findings

router = APIRouter(prefix="/api", tags=["assistant"])


@router.get("/projects/{project_id}/chat", response_model=list[schemas.ChatMessageOut])
def get_chat_history(project_id: str, db: Session = Depends(get_db)):
    return db.query(models.ChatMessage).filter(models.ChatMessage.project_id == project_id) \
        .order_by(models.ChatMessage.created_at).all()


@router.post("/projects/{project_id}/chat", response_model=schemas.ChatMessageOut)
def ask(project_id: str, payload: schemas.ChatAsk, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(404, "Project not found.")

    db.add(models.ChatMessage(project_id=project_id, role="user", content=payload.question))
    db.commit()

    chunks = db.query(models.DocumentChunk).join(models.Document).filter(
        models.Document.project_id == project_id
    ).all()
    findings = db.query(models.Finding).filter(
        models.Finding.project_id == project_id,
        models.Finding.review_status != "rejected",
    ).all()

    if not chunks and not findings:
        content = ("This information is not available in the supplied documents -- because there "
                   "aren't any yet. Upload and analyze a document first.")
        msg = models.ChatMessage(project_id=project_id, role="assistant", content=content, citations_json="[]")
        db.add(msg)
        db.commit()
        db.refresh(msg)
        return msg

    top_chunks = score_chunks(payload.question, chunks, top_n=8)
    top_findings = score_findings(payload.question, findings, top_n=15)

    doc_map = {d.id: d.filename for d in db.query(models.Document).filter(models.Document.project_id == project_id).all()}

    excerpt_block = "\n\n".join(
        f"[Document: {doc_map.get(c.document_id, 'unknown')} | Page {c.page_number}]\n{c.text[:1500]}"
        for c in top_chunks
    )
    findings_block = "\n".join(
        f"- ({f.category}) {f.title}: {f.description} "
        f"[responsible: {f.responsible_party}, source: {doc_map.get(f.document_id, 'unknown')} p.{f.source_page}]"
        for f in top_findings
    )

    user_msg = (
        f"QUESTION: {payload.question}\n\n"
        f"RELEVANT DOCUMENT EXCERPTS:\n{excerpt_block}\n\n"
        f"RELEVANT STRUCTURED FINDINGS:\n{findings_block}\n"
    )

    provider = get_provider()
    try:
        answer = provider.generate(ASSISTANT_SYSTEM_PROMPT, user_msg, max_tokens=1500)
    except LLMError as e:
        raise HTTPException(502, f"LLM provider failed: {e}")

    citations = [
        {"document": doc_map.get(c.document_id, "unknown"), "page": c.page_number}
        for c in top_chunks
    ]

    msg = models.ChatMessage(
        project_id=project_id, role="assistant", content=answer,
        citations_json=json.dumps(citations),
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return msg
