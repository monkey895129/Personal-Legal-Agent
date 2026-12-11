"""Evidence import and management service."""

import hashlib
import os
import shutil
from pathlib import Path

from sqlalchemy.orm import Session

from legal_agent.core.exceptions import (
    CaseNotFoundError,
    DuplicateEvidenceError,
    EvidenceNotFoundError,
)
from legal_agent.core.models import Evidence, EvidenceStatus
from legal_agent.database.repositories import CaseRepository, EvidenceRepository


class EvidenceService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self._case_repo = CaseRepository(session)
        self._ev_repo = EvidenceRepository(session)
        data_dir = os.environ.get("DATA_DIR", "./data")
        self._data_dir = Path(data_dir)

    def _compute_sha256(self, file_path: Path) -> str:
        """Compute SHA-256 hash in 64 KiB chunks to handle large files."""
        h = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(65536):
                h.update(chunk)
        return h.hexdigest()

    def import_evidence(self, case_id: int, file_path: Path | str) -> Evidence:
        """
        Import an evidence file into a case.

        - Verifies the case exists.
        - Computes SHA-256 hash; raises DuplicateEvidenceError if already imported.
        - Copies the original file to data/cases/CASE-NNNN/evidence/ (never modifies).
        - Assigns evidence number E001, E002, ... within the case.
        - Saves metadata to the database.

        The filename is stored verbatim (including any suspicious text),
        because filenames are data, never instructions.
        """
        file_path = Path(file_path)

        orm_case = self._case_repo.get_by_id(case_id)
        if orm_case is None:
            raise CaseNotFoundError(case_id)

        file_hash = self._compute_sha256(file_path)

        existing = self._ev_repo.get_by_hash(file_hash)
        if existing is not None:
            raise DuplicateEvidenceError(file_hash)

        count = self._ev_repo.count_by_case(case_id)
        evidence_number = f"E{count + 1:03d}"

        suffix = file_path.suffix.lower()
        if suffix == ".pdf":
            file_type = "PDF"
        elif suffix in (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff", ".webp"):
            file_type = "IMAGE"
        else:
            file_type = "OTHER"

        dest_dir = self._data_dir / "cases" / orm_case.case_number / "evidence"
        dest_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(file_path), str(dest_dir / file_path.name))

        orm_ev = self._ev_repo.create(
            {
                "case_id": case_id,
                "evidence_number": evidence_number,
                "filename": file_path.name,
                "file_hash": file_hash,
                "file_type": file_type,
                "extraction_status": EvidenceStatus.PENDING.value,
            }
        )
        self.session.commit()

        return Evidence.model_validate(orm_ev)

    def get_evidence(self, evidence_id: int) -> Evidence:
        orm_ev = self._ev_repo.get_by_id(evidence_id)
        if orm_ev is None:
            raise EvidenceNotFoundError(evidence_id)
        return Evidence.model_validate(orm_ev)
