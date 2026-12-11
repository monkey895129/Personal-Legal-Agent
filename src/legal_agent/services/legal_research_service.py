"""
Legal research service. Milestone 4 implementation.

Planned integrations:
- 全國法規資料庫: https://law.moj.gov.tw
- 司法院裁判書查詢: https://judgment.judicial.gov.tw

IMPORTANT: AI knowledge alone is not sufficient for legal research.
Every statute and judgment cited must include source URL, article number,
and version date.
"""


class LegalResearchService:
    def search_statutes(self, keywords: list[str]) -> list[dict]:
        """Search Taiwan statutes by keywords via 全國法規資料庫."""
        raise NotImplementedError("LegalResearchService.search_statutes — Milestone 4")

    def search_judgments(self, keywords: list[str]) -> list[dict]:
        """Search court judgments via 司法院裁判書查詢."""
        raise NotImplementedError("LegalResearchService.search_judgments — Milestone 4")

    def get_statute(self, statute_id: str) -> dict:
        """Fetch a specific statute by ID and return its current text."""
        raise NotImplementedError("LegalResearchService.get_statute — Milestone 4")
