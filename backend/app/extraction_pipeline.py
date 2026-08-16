# app/extraction_pipeline.py
# The assembly line: text -> windows -> per-category LLM extraction -> Findings.
# Runs as a background task so the upload endpoint doesn't sit there blocking
# on a local model chewing through a 40-page spec.

import logging
import itertools

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app import models
from app.document_parser import extract_pages, build_tagged_pages, build_windows
from app.llm_provider import get_provider, LLMError
from app.prompts import SYSTEM_PROMPT, CATEGORY_PROMPTS, CONFLICT_SYSTEM_PROMPT
from app.config import settings

log = logging.getLogger("contract_iq.pipeline")

REQUIRED_KEYS = {
    "title", "description", "responsible_party", "trigger", "deadline",
    "prerequisite", "consequence", "acceptance_criteria",
    "contractual_classification", "risk_level", "confidence", "page",
    "section", "source_text", "is_ambiguous", "is_missing_info",
}


def _safe_str(v):
    return "" if v is None else str(v)


def _row_from_item(category: str, item: dict, project_id: str, document_id: str, window_page_range: str) -> models.Finding:
    return models.Finding(
        project_id=project_id,
        document_id=document_id,
        category=category,
        subtype=_safe_str(item.get("subtype")),
        title=_safe_str(item.get("title")) or "(untitled finding)",
        description=_safe_str(item.get("description")),
        responsible_party=_safe_str(item.get("responsible_party")) or "Unclear",
        pulseiq_owner=_safe_str(item.get("pulseiq_owner")),
        trigger=_safe_str(item.get("trigger")),
        deadline=_safe_str(item.get("deadline")),
        prerequisite=_safe_str(item.get("prerequisite")),
        consequence=_safe_str(item.get("consequence")),
        acceptance_criteria=_safe_str(item.get("acceptance_criteria")),
        scope_classification=_safe_str(item.get("scope_classification")),
        contractual_classification=_safe_str(item.get("contractual_classification")),
        risk_level=_safe_str(item.get("risk_level")),
        confidence=float(item.get("confidence") or 0.5),
        source_page=_safe_str(item.get("page")) or window_page_range,
        source_section=_safe_str(item.get("section")),
        source_paragraph=_safe_str(item.get("paragraph")),
        source_text=_safe_str(item.get("source_text")),
        review_status="ai_extracted",
        is_ambiguous=bool(item.get("is_ambiguous", False)),
        is_missing_info=bool(item.get("is_missing_info", False)),
    )


def run_document_analysis(document_id: str):
    db: Session = SessionLocal()
    try:
        doc = db.query(models.Document).filter(models.Document.id == document_id).first()
        if not doc:
            log.error("Document %s vanished before analysis could start.", document_id)
            return

        doc.analysis_status = "analyzing"
        doc.status = "parsing"
        db.commit()

        try:
            pages = extract_pages(doc.stored_path, doc.filename)
        except Exception as e:
            doc.status = "error"
            doc.analysis_status = "error"
            doc.error_message = f"Parsing failed: {e}"
            db.commit()
            return

        tagged_pages = build_tagged_pages(pages)
        doc.page_count = len(tagged_pages)
        doc.status = "parsed"
        db.commit()

        # Persist chunks for traceability + assistant retrieval.
        db.query(models.DocumentChunk).filter(models.DocumentChunk.document_id == doc.id).delete()
        for idx, pg in enumerate(tagged_pages):
            db.add(models.DocumentChunk(
                document_id=doc.id,
                page_number=pg["page_number"],
                section=pg["section"],
                chunk_index=idx,
                text=pg["text"],
            ))
        db.commit()

        windows = build_windows(tagged_pages, settings.WINDOW_MAX_CHARS, settings.WINDOW_OVERLAP_CHARS)
        provider = get_provider()

        # Clear any prior AI-extracted findings for this document before re-analyzing,
        # but never touch human-reviewed decisions on findings from OTHER documents.
        db.query(models.Finding).filter(
            models.Finding.document_id == doc.id,
            models.Finding.review_status == "ai_extracted",
        ).delete()
        db.commit()

        any_error = False
        for category, prompt in CATEGORY_PROMPTS.items():
            for window in windows:
                if not window["text"].strip():
                    continue
                user_msg = f"{prompt}\n\nSOURCE TEXT (from document '{doc.filename}'):\n{window['text']}"
                try:
                    items = provider.generate_json(SYSTEM_PROMPT, user_msg, max_tokens=4000)
                except LLMError as e:
                    log.warning("Extraction failed for %s / category=%s window=%s: %s",
                                doc.filename, category, window["page_range"], e)
                    any_error = True
                    continue

                if not isinstance(items, list):
                    continue

                for item in items:
                    if not isinstance(item, dict):
                        continue
                    row = _row_from_item(category, item, doc.project_id, doc.id, window["page_range"])
                    db.add(row)
                db.commit()

        doc.analysis_status = "analyzed" if not any_error else "analyzed_with_errors"
        db.commit()

        detect_conflicts_for_project(doc.project_id)

    except Exception as e:
        log.exception("Unhandled failure analyzing document %s", document_id)
        try:
            doc = db.query(models.Document).filter(models.Document.id == document_id).first()
            if doc:
                doc.status = "error"
                doc.analysis_status = "error"
                doc.error_message = str(e)
                db.commit()
        finally:
            pass
    finally:
        db.close()


def detect_conflicts_for_project(project_id: str):
    """Cross-document conflict detection. Only meaningful once >1 document
    exists in the project, otherwise a document can't conflict with itself."""
    db: Session = SessionLocal()
    try:
        docs = db.query(models.Document).filter(
            models.Document.project_id == project_id,
            models.Document.analysis_status.in_(["analyzed", "analyzed_with_errors"]),
        ).all()
        if len(docs) < 2:
            return

        provider = get_provider()

        for doc_a, doc_b in itertools.combinations(docs, 2):
            for category in ["scope", "schedule", "responsibility", "technical", "procurement", "testing_acceptance"]:
                findings_a = db.query(models.Finding).filter(
                    models.Finding.document_id == doc_a.id,
                    models.Finding.category == category,
                    models.Finding.review_status != "rejected",
                ).limit(25).all()
                findings_b = db.query(models.Finding).filter(
                    models.Finding.document_id == doc_b.id,
                    models.Finding.category == category,
                    models.Finding.review_status != "rejected",
                ).limit(25).all()
                if not findings_a or not findings_b:
                    continue

                def _brief(f):
                    return f"{f.title} :: {f.description[:200]}"

                payload = (
                    f"FINDINGS_A (from '{doc_a.filename}'):\n" +
                    "\n".join(f"[{i}] {_brief(f)}" for i, f in enumerate(findings_a)) +
                    f"\n\nFINDINGS_B (from '{doc_b.filename}'):\n" +
                    "\n".join(f"[{i}] {_brief(f)}" for i, f in enumerate(findings_b))
                )
                try:
                    results = provider.generate_json(CONFLICT_SYSTEM_PROMPT, payload, max_tokens=2000)
                except LLMError as e:
                    log.warning("Conflict detection failed for %s vs %s / %s: %s",
                                doc_a.filename, doc_b.filename, category, e)
                    continue

                if not isinstance(results, list):
                    continue

                for c in results:
                    if not isinstance(c, dict):
                        continue
                    try:
                        idx_a = int(c.get("finding_a_index"))
                        idx_b = int(c.get("finding_b_index"))
                        fa = findings_a[idx_a]
                        fb = findings_b[idx_b]
                    except (TypeError, ValueError, IndexError):
                        continue

                    db.add(models.Conflict(
                        project_id=project_id,
                        conflict_type=_safe_str(c.get("conflict_type")),
                        description=_safe_str(c.get("description")),
                        finding_a_id=fa.id,
                        finding_b_id=fb.id,
                    ))
        db.commit()
    finally:
        db.close()
