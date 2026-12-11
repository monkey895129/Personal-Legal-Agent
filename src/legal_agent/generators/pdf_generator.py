"""PDF generator (DOCX → PDF via LibreOffice). Milestone 4 implementation."""

from pathlib import Path


class PDFGenerator:
    def convert_docx_to_pdf(self, docx_path: Path) -> Path:
        """
        Convert a DOCX file to PDF using LibreOffice headless mode.

        Returns:
            Path to the generated PDF file.
        """
        raise NotImplementedError("PDFGenerator.convert_docx_to_pdf — Milestone 4")
