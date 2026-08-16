# app/schemas.py
# Pydantic I/O contracts. If your frontend sends garbage, it dies here, not in
# my database.

import datetime as dt
from typing import Optional, List
from pydantic import BaseModel


class ProjectCreate(BaseModel):
    name: str
    description: str = ""


class ProjectOut(BaseModel):
    id: str
    name: str
    description: str
    created_at: dt.datetime

    class Config:
        from_attributes = True


class DocumentOut(BaseModel):
    id: str
    project_id: str
    filename: str
    doc_type: str
    classification: str
    version: str
    source_authority: str
    supersedes_id: Optional[str]
    status: str
    analysis_status: str
    page_count: int
    upload_date: dt.datetime
    error_message: str

    class Config:
        from_attributes = True


class DocumentUpdate(BaseModel):
    doc_type: Optional[str] = None
    classification: Optional[str] = None
    version: Optional[str] = None
    source_authority: Optional[str] = None
    supersedes_id: Optional[str] = None


class ChunkOut(BaseModel):
    id: str
    page_number: Optional[int]
    section: Optional[str]
    chunk_index: int
    text: str

    class Config:
        from_attributes = True


class FindingOut(BaseModel):
    id: str
    project_id: str
    document_id: str
    category: str
    subtype: str
    title: str
    description: str
    responsible_party: str
    pulseiq_owner: str
    trigger: str
    deadline: str
    prerequisite: str
    consequence: str
    acceptance_criteria: str
    scope_classification: str
    contractual_classification: str
    risk_level: str
    confidence: float
    source_page: str
    source_section: str
    source_paragraph: str
    source_text: str
    extracted_at: dt.datetime
    review_status: str
    reviewer_notes: str
    linked_record_type: str
    is_ambiguous: bool
    is_missing_info: bool

    class Config:
        from_attributes = True


class FindingReviewUpdate(BaseModel):
    review_status: Optional[str] = None   # accepted/rejected/needs_clarification/superseded/human_review_required
    reviewer_notes: Optional[str] = None
    linked_record_type: Optional[str] = None  # Requirement/Risk/Issue/Dependency/Task/RFI
    # allow direct edits during human review
    title: Optional[str] = None
    description: Optional[str] = None
    responsible_party: Optional[str] = None
    pulseiq_owner: Optional[str] = None
    trigger: Optional[str] = None
    deadline: Optional[str] = None
    prerequisite: Optional[str] = None
    consequence: Optional[str] = None
    acceptance_criteria: Optional[str] = None
    risk_level: Optional[str] = None


class ConflictOut(BaseModel):
    id: str
    project_id: str
    conflict_type: str
    description: str
    finding_a_id: Optional[str]
    finding_b_id: Optional[str]
    resolution_notes: str
    status: str
    detected_at: dt.datetime

    class Config:
        from_attributes = True


class ConflictUpdate(BaseModel):
    status: Optional[str] = None
    resolution_notes: Optional[str] = None


class ChatAsk(BaseModel):
    question: str


class ChatMessageOut(BaseModel):
    id: str
    role: str
    content: str
    citations_json: str
    created_at: dt.datetime

    class Config:
        from_attributes = True


class DashboardOut(BaseModel):
    documents_total: int
    documents_analyzed: int
    findings_total: int
    obligations_total: int
    risks_total: int
    scope_exposures_total: int
    dependencies_total: int
    schedule_items_total: int
    submittals_total: int
    conflicts_open: int
    review_required: int
    critical_findings: List[FindingOut]
