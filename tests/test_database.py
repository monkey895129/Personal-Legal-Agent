"""Tests for database layer: connection, ORM models, and repositories."""

import pytest

from legal_agent.database.connection import get_engine, get_session, init_db
from legal_agent.database.repositories import CaseRepository, EvidenceRepository


@pytest.fixture
def engine():
    eng = get_engine("sqlite:///:memory:")
    init_db(eng)
    return eng


def test_init_db_creates_tables(engine):
    from sqlalchemy import inspect

    inspector = inspect(engine)
    table_names = inspector.get_table_names()
    assert "cases" in table_names
    assert "evidence" in table_names
    assert "timeline_events" in table_names
    assert "persons" in table_names
    assert "documents" in table_names


def test_create_and_get_case(engine):
    with get_session(engine) as session:
        repo = CaseRepository(session)
        case = repo.create(
            {"title": "Test Case", "case_type": "CRIMINAL", "case_number": "CASE-0001"}
        )
        session.commit()
        fetched = repo.get_by_id(case.id)
        assert fetched is not None
        assert fetched.title == "Test Case"
        assert fetched.status == "OPEN"


def test_list_cases_empty(engine):
    with get_session(engine) as session:
        repo = CaseRepository(session)
        assert repo.list_all() == []


def test_case_count(engine):
    with get_session(engine) as session:
        repo = CaseRepository(session)
        repo.create({"title": "A", "case_type": "CRIMINAL", "case_number": "CASE-0001"})
        repo.create({"title": "B", "case_type": "CIVIL", "case_number": "CASE-0002"})
        session.commit()
        assert repo.count() == 2


def test_evidence_hash_lookup(engine):
    with get_session(engine) as session:
        # Create a case first (foreign key)
        case_repo = CaseRepository(session)
        case = case_repo.create(
            {"title": "Test", "case_type": "CRIMINAL", "case_number": "CASE-0001"}
        )
        session.commit()

        ev_repo = EvidenceRepository(session)
        ev_repo.create(
            {
                "case_id": case.id,
                "evidence_number": "E001",
                "filename": "a.pdf",
                "file_hash": "abc123",
                "file_type": "PDF",
            }
        )
        session.commit()

        existing = ev_repo.get_by_hash("abc123")
        assert existing is not None
        assert existing.evidence_number == "E001"


def test_evidence_hash_not_found(engine):
    with get_session(engine) as session:
        ev_repo = EvidenceRepository(session)
        assert ev_repo.get_by_hash("nonexistent") is None
