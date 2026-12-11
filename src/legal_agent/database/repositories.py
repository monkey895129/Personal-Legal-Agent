"""
Repository pattern for database access.

All database queries must go through these repositories.
Services must NEVER query the database directly.
"""

from sqlalchemy.orm import Session

from legal_agent.database.models import CaseORM, EvidenceORM, TimelineEventORM


class CaseRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, data: dict) -> CaseORM:
        case = CaseORM(**data)
        self.session.add(case)
        self.session.flush()
        return case

    def get_by_id(self, case_id: int) -> CaseORM | None:
        return self.session.get(CaseORM, case_id)

    def list_all(self) -> list[CaseORM]:
        return self.session.query(CaseORM).order_by(CaseORM.created_at).all()

    def count(self) -> int:
        return self.session.query(CaseORM).count()


class EvidenceRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, data: dict) -> EvidenceORM:
        evidence = EvidenceORM(**data)
        self.session.add(evidence)
        self.session.flush()
        return evidence

    def get_by_id(self, evidence_id: int) -> EvidenceORM | None:
        return self.session.get(EvidenceORM, evidence_id)

    def get_by_hash(self, file_hash: str) -> EvidenceORM | None:
        return (
            self.session.query(EvidenceORM).filter_by(file_hash=file_hash).first()
        )

    def count_by_case(self, case_id: int) -> int:
        return (
            self.session.query(EvidenceORM).filter_by(case_id=case_id).count()
        )

    def list_by_case(self, case_id: int) -> list[EvidenceORM]:
        return (
            self.session.query(EvidenceORM)
            .filter_by(case_id=case_id)
            .order_by(EvidenceORM.id)
            .all()
        )


class TimelineRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, data: dict) -> TimelineEventORM:
        event = TimelineEventORM(**data)
        self.session.add(event)
        self.session.flush()
        return event

    def get_by_case(self, case_id: int) -> list[TimelineEventORM]:
        return (
            self.session.query(TimelineEventORM)
            .filter_by(case_id=case_id)
            .order_by(TimelineEventORM.event_date)
            .all()
        )
