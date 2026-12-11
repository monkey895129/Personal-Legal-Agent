"""Case management service."""

import os
from pathlib import Path

from sqlalchemy.orm import Session

from legal_agent.core.exceptions import CaseNotFoundError
from legal_agent.core.models import Case, CaseStatus, CaseType
from legal_agent.database.repositories import CaseRepository


class CaseService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self._repo = CaseRepository(session)
        data_dir = os.environ.get("DATA_DIR", "./data")
        self._data_dir = Path(data_dir)

    def create_case(self, title: str, case_type: CaseType, description: str = "") -> Case:
        """
        Create a new case with an auto-incremented CASE-NNNN number.
        Also creates the case directory structure under DATA_DIR/cases/.
        """
        count = self._repo.count()
        case_number = f"CASE-{count + 1:04d}"

        orm_case = self._repo.create(
            {
                "case_number": case_number,
                "title": title,
                "case_type": case_type.value,
                "status": CaseStatus.OPEN.value,
                "description": description,
            }
        )
        self.session.commit()

        # Create case directory structure
        case_dir = self._data_dir / "cases" / case_number
        for subdir in ("evidence", "extracted", "analysis", "documents"):
            (case_dir / subdir).mkdir(parents=True, exist_ok=True)

        return Case.model_validate(orm_case)

    def get_case(self, case_id: int) -> Case:
        orm_case = self._repo.get_by_id(case_id)
        if orm_case is None:
            raise CaseNotFoundError(case_id)
        return Case.model_validate(orm_case)

    def list_cases(self) -> list[Case]:
        return [Case.model_validate(c) for c in self._repo.list_all()]
