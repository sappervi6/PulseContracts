# app/models.py
# Data model for Contract IQ. Every Finding carries its source citation because
# an AI claim with no receipts is just a hallucination in a nice suit.

import uuid
import datetime as dt

from sqlalchemy import (
    Column, String, Integer, Float, Text, ForeignKey, DateTime, Boolean
)
from sqlalchemy.orm import relationship

from app.database import Base


def _uuid():
    return str(uuid.uuid4())


def _now():
    return dt.datetime.utcnow()


class Project(Base):
    __tablename__ = "projects"

    id = Column(String, primary_key=True, default=_uuid)
    name = Column(String, nullable=False)
    description = Column(Text, default="")
    created_at = Column(DateTime, default=_now)

    documents = relationship("Document", back_populates="project", cascade="all, delete-orphan")
    findings = relationship("Finding", back_populates="project", cascade="all, delete-orphan")
    conflicts = relationship("Conflict", back_populates="project", cascade="all, delete-orphan")
    chat_messages = relationship("ChatMessage", back_populates="project", cascade="all, delete-orphan")


class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True, default=_uuid)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)

    filename = Column(String, nullable=False)
    stored_path = Column(String, nullable=False)
    doc_type = Column(String, default="Unclassified")  # Contract, Specification, SOW, Proposal, Addendum, Drawing, ...
    classification = Column(String, default="Informational")  # Contractual/Specification/Reference/Informational/Superseded
    version = Column(String, default="1")
    source_authority = Column(String, default="Unspecified")
    supersedes_id = Column(String, ForeignKey("documents.id"), nullable=True)

    status = Column(String, default="uploaded")           # uploaded/parsing/parsed/error
    analysis_status = Column(String, default="not_started")  # not_started/analyzing/analyzed/error
    page_count = Column(Integer, default=0)

    upload_date = Column(DateTime, default=_now)
    error_message = Column(Text, default="")

    project = relationship("Project", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")
    findings = relationship("Finding", back_populates="document", cascade="all, delete-orphan")


class DocumentChunk(Base):
    """Page/section-tagged text used for citation + AI assistant retrieval."""
    __tablename__ = "document_chunks"

    id = Column(String, primary_key=True, default=_uuid)
    document_id = Column(String, ForeignKey("documents.id"), nullable=False)

    page_number = Column(Integer, nullable=True)
    section = Column(String, nullable=True)
    chunk_index = Column(Integer, default=0)
    text = Column(Text, nullable=False)

    document = relationship("Document", back_populates="chunks")


CATEGORIES = [
    "scope", "obligation", "responsibility", "schedule", "submittal",
    "procurement", "technical", "dependency", "site_readiness",
    "testing_acceptance", "training", "closeout", "warranty", "standard", "risk",
]

REVIEW_STATUSES = [
    "ai_extracted", "human_review_required", "accepted", "rejected",
    "needs_clarification", "superseded",
]

CONTRACTUAL_CLASSIFICATIONS = [
    "mandatory", "conditional", "advisory", "informational", "definition",
    "reference", "exception", "prohibition",
]

SCOPE_CLASSIFICATIONS = ["explicit", "implied", "potential", "unclear"]

RISK_LEVELS = ["low", "medium", "high", "critical"]


class Finding(Base):
    """
    The workhorse table. One row = one extracted, source-traced item, whatever
    category it belongs to. This IS the Requirement Register, the Obligation
    Register, the Responsibility Matrix, the Risk Log, etc. -- filtered by
    `category`. One table, many hats. Don't @ me about normalization.
    """
    __tablename__ = "findings"

    id = Column(String, primary_key=True, default=_uuid)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)
    document_id = Column(String, ForeignKey("documents.id"), nullable=False)

    category = Column(String, nullable=False)          # see CATEGORIES
    subtype = Column(String, default="")                # e.g. "long_lead_equipment", "notification_period"

    title = Column(String, nullable=False)
    description = Column(Text, default="")

    responsible_party = Column(String, default="Unclear")
    pulseiq_owner = Column(String, default="")           # AV Contractor's internal owner, if determinable
    trigger = Column(Text, default="")
    deadline = Column(Text, default="")                  # duration or date text as written, never invented
    prerequisite = Column(Text, default="")
    consequence = Column(Text, default="")
    acceptance_criteria = Column(Text, default="")

    scope_classification = Column(String, default="")     # explicit/implied/potential/unclear
    contractual_classification = Column(String, default="")  # mandatory/conditional/advisory/...
    risk_level = Column(String, default="")               # low/medium/high/critical (exposure/risk items)

    confidence = Column(Float, default=0.5)                # 0..1, model's self-reported confidence

    source_page = Column(String, default="")
    source_section = Column(String, default="")
    source_paragraph = Column(String, default="")
    source_text = Column(Text, default="")
    extracted_at = Column(DateTime, default=_now)

    review_status = Column(String, default="ai_extracted")
    reviewer_notes = Column(Text, default="")

    linked_record_type = Column(String, default="")   # Requirement/Risk/Issue/Dependency/Task/RFI once promoted
    is_ambiguous = Column(Boolean, default=False)
    is_missing_info = Column(Boolean, default=False)

    project = relationship("Project", back_populates="findings")
    document = relationship("Document", back_populates="findings")


class Conflict(Base):
    __tablename__ = "conflicts"

    id = Column(String, primary_key=True, default=_uuid)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)

    conflict_type = Column(String, default="")  # requirement/date/equipment/quantity/responsibility/standard/scope/acceptance
    description = Column(Text, nullable=False)

    finding_a_id = Column(String, ForeignKey("findings.id"), nullable=True)
    finding_b_id = Column(String, ForeignKey("findings.id"), nullable=True)

    resolution_notes = Column(Text, default="Human review required.")
    status = Column(String, default="open")  # open/resolved/dismissed

    detected_at = Column(DateTime, default=_now)

    project = relationship("Project", back_populates="conflicts")
    finding_a = relationship("Finding", foreign_keys=[finding_a_id])
    finding_b = relationship("Finding", foreign_keys=[finding_b_id])


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(String, primary_key=True, default=_uuid)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False)

    role = Column(String, nullable=False)  # user/assistant
    content = Column(Text, nullable=False)
    citations_json = Column(Text, default="[]")
    created_at = Column(DateTime, default=_now)

    project = relationship("Project", back_populates="chat_messages")
