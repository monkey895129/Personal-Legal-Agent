"""MCP tools for case management."""

from mcp.server.fastmcp import FastMCP
from sqlalchemy import Engine

from legal_agent.core.models import CaseType
from legal_agent.database.connection import get_session
from legal_agent.services.case_service import CaseService


def register(mcp: FastMCP, engine: Engine) -> None:

    @mcp.tool()
    def create_case(title: str, case_type: str, description: str = "") -> dict:
        """
        建立新的法律案件，並自動建立案件資料夾結構。

        Args:
            title: 案件標題（例：「藍頊吉塔誹謗案」）
            case_type: 「CRIMINAL」（刑事）或「CIVIL」（民事）
            description: 案件描述（選填）

        Returns:
            {case_id, case_number, title}
        """
        try:
            ct = CaseType(case_type.upper())
        except ValueError:
            return {"status": "error", "message": f"case_type 必須是 CRIMINAL 或 CIVIL，收到：{case_type}"}

        try:
            with get_session(engine) as session:
                svc = CaseService(session)
                case = svc.create_case(title, ct, description)
            return {
                "status": "ok",
                "case_id": case.id,
                "case_number": case.case_number,
                "title": case.title,
            }
        except Exception as exc:
            return {"status": "error", "message": str(exc)}

    @mcp.tool()
    def get_case(case_id: int) -> dict:
        """
        取得指定案件的詳細資料。

        Args:
            case_id: 案件 ID（create_case 回傳的 case_id）
        """
        try:
            with get_session(engine) as session:
                svc = CaseService(session)
                case = svc.get_case(case_id)
            return {"status": "ok", "case": case.model_dump(mode="json")}
        except Exception as exc:
            return {"status": "error", "message": str(exc)}

    @mcp.tool()
    def list_cases() -> dict:
        """列出所有案件（case_id、case_number、title、status）。"""
        try:
            with get_session(engine) as session:
                svc = CaseService(session)
                cases = svc.list_cases()
            return {
                "status": "ok",
                "total": len(cases),
                "cases": [
                    {
                        "case_id": c.id,
                        "case_number": c.case_number,
                        "title": c.title,
                        "case_type": c.case_type,
                        "status": c.status,
                    }
                    for c in cases
                ],
            }
        except Exception as exc:
            return {"status": "error", "message": str(exc)}
