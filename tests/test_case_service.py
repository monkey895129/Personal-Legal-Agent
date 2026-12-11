"""Tests for CaseService."""

import pytest

from legal_agent.core.models import CaseType
from legal_agent.database.connection import get_engine, get_session, init_db
from legal_agent.services.case_service import CaseService


@pytest.fixture
def service(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    engine = get_engine("sqlite:///:memory:")
    init_db(engine)
    with get_session(engine) as session:
        yield CaseService(session)


def test_create_case_generates_number(service):
    case = service.create_case("誹謗案", CaseType.CRIMINAL, "測試案件")
    assert case.case_number == "CASE-0001"


def test_create_case_makes_directories(service, tmp_path):
    service.create_case("Test", CaseType.CIVIL, "")
    case_dir = tmp_path / "cases" / "CASE-0001"
    assert (case_dir / "evidence").exists()
    assert (case_dir / "extracted").exists()
    assert (case_dir / "analysis").exists()
    assert (case_dir / "documents").exists()


def test_duplicate_case_number_increments(service):
    service.create_case("Case A", CaseType.CRIMINAL, "")
    case2 = service.create_case("Case B", CaseType.CIVIL, "")
    assert case2.case_number == "CASE-0002"


def test_get_case_returns_case(service):
    created = service.create_case("Test", CaseType.CRIMINAL, "desc")
    fetched = service.get_case(created.id)
    assert fetched.title == "Test"
    assert fetched.case_number == "CASE-0001"


def test_get_case_not_found(service):
    from legal_agent.core.exceptions import CaseNotFoundError

    with pytest.raises(CaseNotFoundError):
        service.get_case(9999)


def test_list_cases(service):
    service.create_case("A", CaseType.CRIMINAL, "")
    service.create_case("B", CaseType.CIVIL, "")
    cases = service.list_cases()
    assert len(cases) == 2
