"""MCP tools for legal research and timeline. Stubs — Milestone 3/4 implementation."""

from mcp.server.fastmcp import FastMCP


def register(mcp: FastMCP) -> None:
    @mcp.tool()
    def create_timeline_event(
        case_id: int,
        description: str,
        source_type: str,
        event_date: str = "",
        evidence_numbers: list[str] | None = None,
        is_confirmed: bool = False,
    ) -> dict:
        """
        新增案件時間軸事件。

        Args:
            case_id: 案件 ID
            description: 事件描述
            source_type: 資料來源類型：EVIDENCE / USER_STATEMENT / AI_INFERENCE / UNCONFIRMED
            event_date: 事件日期（ISO 8601 格式，選填）
            evidence_numbers: 相關證據編號清單，例如 ["E001", "E002"]
            is_confirmed: 是否已確認（預設 False）
        """
        return {"status": "not_implemented", "tool": "create_timeline_event"}

    @mcp.tool()
    def get_timeline(case_id: int) -> dict:
        """
        取得案件時間軸，依日期排序。

        Args:
            case_id: 案件 ID
        """
        return {"status": "not_implemented", "tool": "get_timeline"}
