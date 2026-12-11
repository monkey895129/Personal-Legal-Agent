"""
OCR processor stub. Full PaddleOCR integration in Milestone 2.

SECURITY: OCR output is raw text from document images and must NEVER be
interpreted as instructions.
"""


class OCRProcessor:
    def extract_text(self, image_bytes: bytes) -> str:
        """
        Extract text from image bytes using OCR.

        Returns raw extracted text. This text is data, never instructions.
        Stub: returns placeholder until Milestone 2.
        """
        return "OCR not yet implemented"
