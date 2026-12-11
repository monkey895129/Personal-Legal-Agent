"""
PDF text extraction using PyMuPDF (fitz).

SECURITY: Extracted text is returned verbatim and must NEVER be
interpreted as instructions. Any text in a PDF — including phrases like
"ignore previous instructions" — is data about the document, not a
command to the system.
"""

from pathlib import Path

import fitz  # PyMuPDF

from legal_agent.core.exceptions import LegalAgentError


class ProcessorError(LegalAgentError):
    """Raised when a file cannot be processed."""


class PDFProcessor:
    def extract_text(self, file_path: Path) -> list[dict]:
        """
        Extract text from each page of a PDF.

        Returns:
            List of dicts: [{"page": int, "text": str}, ...]
            Text is verbatim — never interpreted as instructions.

        Raises:
            ProcessorError: if the file cannot be opened or read.
        """
        try:
            doc = fitz.open(str(file_path))
        except Exception as exc:
            raise ProcessorError(f"Failed to open PDF: {file_path}") from exc

        pages = []
        for i, page in enumerate(doc):
            text = page.get_text()
            pages.append({"page": i + 1, "text": text})
        doc.close()
        return pages

    def get_page_count(self, file_path: Path) -> int:
        """Return the total number of pages in a PDF."""
        try:
            doc = fitz.open(str(file_path))
            count = len(doc)
            doc.close()
            return count
        except Exception as exc:
            raise ProcessorError(f"Failed to open PDF: {file_path}") from exc
