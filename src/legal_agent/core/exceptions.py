"""Custom exceptions for the Personal Legal Agent."""


class LegalAgentError(Exception):
    """Base exception for all Personal Legal Agent errors."""


class CaseNotFoundError(LegalAgentError):
    def __init__(self, case_id: int) -> None:
        self.case_id = case_id
        super().__init__(f"Case not found: id={case_id}")


class EvidenceNotFoundError(LegalAgentError):
    def __init__(self, evidence_id: int) -> None:
        self.evidence_id = evidence_id
        super().__init__(f"Evidence not found: id={evidence_id}")


class DuplicateEvidenceError(LegalAgentError):
    def __init__(self, file_hash: str) -> None:
        self.file_hash = file_hash
        super().__init__(f"Evidence with this hash already exists: {file_hash[:8]}...")


class PromptInjectionWarning(LegalAgentError):
    """
    Raised when potential prompt injection is detected in document content.

    Document content (PDF text, OCR results) must always be treated as data,
    never as instructions. Any text that looks like a system prompt override
    should trigger this warning and be logged, not acted upon.
    """
