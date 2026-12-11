"""
Request and response schemas for MCP tools.

Separate from domain models (models.py) to keep API contracts explicit.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from legal_agent.core.models import CaseType, SourceType


class CreateCaseRequest(BaseModel):
    title: str
    case_type: CaseType
    description: str = ""


class ImportEvidenceRequest(BaseModel):
    case_id: int
    file_path: str  # Converted to Path in the service layer


class CreateTimelineEventRequest(BaseModel):
    case_id: int
    description: str
    event_date: Optional[datetime] = None
    source_type: SourceType
    evidence_numbers: list[str] = []
    is_confirmed: bool = False


class GenerateDocumentRequest(BaseModel):
    case_id: int
    doc_type: str  # e.g. "告訴狀", "民事起訴狀"
