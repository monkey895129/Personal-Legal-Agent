"""
Pydantic data models for the Personal Legal Agent.

These are the domain models used throughout the application.
They are distinct from the SQLAlchemy ORM models in database/models.py.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class CaseType(str, Enum):
    CRIMINAL = "CRIMINAL"  # 刑事
    CIVIL = "CIVIL"  # 民事


class CaseStatus(str, Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    CLOSED = "CLOSED"


class EvidenceStatus(str, Enum):
    PENDING = "PENDING"
    EXTRACTED = "EXTRACTED"
    OCR_DONE = "OCR_DONE"
    REVIEWED = "REVIEWED"


class SourceType(str, Enum):
    """
    Classifies the reliability/origin of a fact.

    - EVIDENCE: directly confirmed by documentary evidence
    - USER_STATEMENT: stated by the user, no documentary proof yet
    - AI_INFERENCE: inferred by AI — must NOT be treated as confirmed fact
    - UNCONFIRMED: existence suspected but date/detail unclear
    """

    EVIDENCE = "EVIDENCE"
    USER_STATEMENT = "USER_STATEMENT"
    AI_INFERENCE = "AI_INFERENCE"
    UNCONFIRMED = "UNCONFIRMED"


# ---------------------------------------------------------------------------
# Domain models
# ---------------------------------------------------------------------------


class EvidenceReference(BaseModel):
    """A citation linking a fact to a specific piece of evidence."""

    model_config = ConfigDict(from_attributes=True)

    evidence_id: int
    evidence_number: str  # e.g. "E001"
    page: Optional[int] = None
    excerpt: Optional[str] = None  # verbatim quote from the evidence


class Person(BaseModel):
    """A party or witness in a case."""

    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    case_id: int
    name: str
    role: str  # e.g. "告訴人", "被告", "證人"
    contact_info: Optional[str] = None


class Evidence(BaseModel):
    """An imported piece of evidence (PDF, image, etc.)."""

    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    case_id: int
    evidence_number: str  # e.g. "E001"
    filename: str
    file_hash: str  # SHA-256 hex digest of the original file
    file_type: str  # "PDF", "IMAGE", "OTHER"
    extraction_status: EvidenceStatus = EvidenceStatus.PENDING
    facts: list[dict] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TimelineEvent(BaseModel):
    """A dated event in the case timeline."""

    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    case_id: int
    event_date: Optional[datetime] = None
    description: str
    source_type: SourceType
    evidence_refs: list[EvidenceReference] = Field(default_factory=list)
    is_confirmed: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Case(BaseModel):
    """A legal case."""

    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    case_number: str  # e.g. "CASE-0001"
    title: str
    case_type: CaseType
    status: CaseStatus = CaseStatus.OPEN
    parties: list[Person] = Field(default_factory=list)
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Document(BaseModel):
    """A generated legal document (DOCX or PDF)."""

    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    case_id: int
    doc_type: str  # e.g. "告訴狀", "案件事實報告", "證據清冊"
    filename: str
    version: int = 1
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
