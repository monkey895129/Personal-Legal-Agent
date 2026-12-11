"""
Document generation and management service. Milestone 4 implementation.

IMPORTANT: A generated document is a DRAFT until the user explicitly confirms it.
Never mark a document as finalized without user approval.
"""

from pathlib import Path

from sqlalchemy.orm import Session


class DocumentService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def generate_case_report(self, case_id: int) -> Path:
        """
        Generate a case facts summary report (DOCX).

        Returns the path to the generated file.
        """
        raise NotImplementedError("DocumentService.generate_case_report — Milestone 4")

    def generate_legal_document(self, case_id: int, doc_type: str) -> Path:
        """
        Generate a legal document draft (e.g., 告訴狀, 民事起訴狀) as DOCX.

        The returned document is a DRAFT. The user must confirm before it
        is treated as a final document.
        """
        raise NotImplementedError(
            "DocumentService.generate_legal_document — Milestone 4"
        )

    def export_to_pdf(self, docx_path: Path) -> Path:
        """Convert a confirmed DOCX file to PDF via LibreOffice."""
        raise NotImplementedError("DocumentService.export_to_pdf — Milestone 4")
