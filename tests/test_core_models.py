"""Tests for core Pydantic models."""

from legal_agent.core.models import (
    Case,
    CaseStatus,
    CaseType,
    Evidence,
    EvidenceReference,
    EvidenceStatus,
    SourceType,
    TimelineEvent,
)


def test_case_creation():
    case = Case(case_number="CASE-0001", title="Test", case_type=CaseType.CRIMINAL)
    assert case.status == CaseStatus.OPEN
    assert case.parties == []


def test_case_civil_type():
    case = Case(case_number="CASE-0002", title="Civil Test", case_type=CaseType.CIVIL)
    assert case.case_type == CaseType.CIVIL


def test_evidence_default_status():
    ev = Evidence(
        case_id=1,
        evidence_number="E001",
        filename="test.pdf",
        file_hash="abc",
        file_type="PDF",
    )
    assert ev.extraction_status == EvidenceStatus.PENDING
    assert ev.facts == []


def test_timeline_event_source_type():
    event = TimelineEvent(
        case_id=1,
        description="Something happened",
        source_type=SourceType.AI_INFERENCE,
        is_confirmed=False,
    )
    assert event.is_confirmed is False
    assert event.source_type == SourceType.AI_INFERENCE


def test_evidence_reference():
    ref = EvidenceReference(
        evidence_id=1,
        evidence_number="E001",
        page=3,
        excerpt="relevant text",
    )
    assert ref.page == 3
    assert ref.excerpt == "relevant text"


def test_timeline_event_evidence_refs_default():
    event = TimelineEvent(
        case_id=1,
        description="Event",
        source_type=SourceType.USER_STATEMENT,
    )
    assert event.evidence_refs == []
