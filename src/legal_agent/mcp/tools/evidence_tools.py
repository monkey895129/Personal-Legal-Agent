"""MCP tools for evidence management."""

import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from sqlalchemy import Engine

from legal_agent.core.exceptions import DuplicateEvidenceError, EvidenceNotFoundError
from legal_agent.database.connection import get_session
from legal_agent.database.repositories import CaseRepository
from legal_agent.processors.image_processor import ImageProcessor, ProcessorError as ImageError
from legal_agent.processors.pdf_processor import PDFProcessor, ProcessorError as PDFError
from legal_agent.services.evidence_service import EvidenceService


def _case_evidence_dir(engine: Engine, case_id: int, evidence_filename: str) -> Path:
    """Resolve the full path to an evidence file inside the case's evidence/ folder."""
    data_dir = Path(os.environ.get("DATA_DIR", "./data"))
    with get_session(engine) as session:
        case_orm = CaseRepository(session).get_by_id(case_id)
    if case_orm is None:
        raise FileNotFoundError(f"Case {case_id} not found")
    return data_dir / "cases" / case_orm.case_number / "evidence" / evidence_filename


def register(mcp: FastMCP, engine: Engine) -> None:

    @mcp.tool()
    def import_evidence(case_id: int, file_path: str) -> dict:
        """
        匯入證據檔案至案件（PDF、圖片、或其他）。
        檔案會以 SHA-256 去重，並複製至案件的 evidence/ 資料夾。

        Args:
            case_id: 案件 ID
            file_path: 證據檔案的完整路徑

        Returns:
            {evidence_id, evidence_number, file_type}
        """
        try:
            with get_session(engine) as session:
                svc = EvidenceService(session)
                ev = svc.import_evidence(case_id, Path(file_path))
            return {
                "status": "ok",
                "evidence_id": ev.id,
                "evidence_number": ev.evidence_number,
                "filename": ev.filename,
                "file_type": ev.file_type,
            }
        except DuplicateEvidenceError:
            return {"status": "duplicate", "message": "此檔案已匯入（SHA-256 相同），略過。"}
        except Exception as exc:
            return {"status": "error", "message": str(exc)}

    @mcp.tool()
    def read_pdf_evidence(evidence_id: int) -> dict:
        """
        讀取 PDF 證據，回傳每頁文字內容（逐字擷取，不詮釋）。

        Args:
            evidence_id: 證據 ID

        Returns:
            {evidence_number, filename, total_pages, pages: [{page, text}]}
        """
        try:
            with get_session(engine) as session:
                svc = EvidenceService(session)
                ev = svc.get_evidence(evidence_id)
                case_orm = CaseRepository(session).get_by_id(ev.case_id)

            if case_orm is None:
                return {"status": "error", "message": f"案件 {ev.case_id} 不存在"}

            data_dir = Path(os.environ.get("DATA_DIR", "./data"))
            file_path = data_dir / "cases" / case_orm.case_number / "evidence" / ev.filename

            processor = PDFProcessor()
            pages = processor.extract_text(file_path)
            return {
                "status": "ok",
                "evidence_number": ev.evidence_number,
                "filename": ev.filename,
                "total_pages": len(pages),
                "pages": pages,
            }
        except EvidenceNotFoundError:
            return {"status": "error", "message": f"證據 ID {evidence_id} 不存在"}
        except PDFError as exc:
            return {"status": "error", "message": f"PDF 解析失敗：{exc}"}
        except Exception as exc:
            return {"status": "error", "message": str(exc)}

    @mcp.tool()
    def read_image_evidence(evidence_id: int) -> dict:
        """
        使用 Claude Vision 分析圖片證據，逐字擷取所有可見文字、時間戳、帳號資訊。

        Args:
            evidence_id: 證據 ID（必須是 IMAGE 類型）

        Returns:
            {evidence_number, filename, all_text, platform, content_type,
             timestamps, account_names, image_quality, unreadable_areas}
        """
        try:
            with get_session(engine) as session:
                svc = EvidenceService(session)
                ev = svc.get_evidence(evidence_id)
                case_orm = CaseRepository(session).get_by_id(ev.case_id)

            if case_orm is None:
                return {"status": "error", "message": f"案件 {ev.case_id} 不存在"}

            if ev.file_type != "IMAGE":
                return {
                    "status": "error",
                    "message": f"證據 {ev.evidence_number} 不是圖片（類型：{ev.file_type}），請使用 read_pdf_evidence",
                }

            data_dir = Path(os.environ.get("DATA_DIR", "./data"))
            file_path = data_dir / "cases" / case_orm.case_number / "evidence" / ev.filename

            processor = ImageProcessor()
            analysis = processor.analyze_image(file_path)
            return {
                "status": "ok",
                "evidence_number": ev.evidence_number,
                "filename": ev.filename,
                **analysis,
            }
        except EvidenceNotFoundError:
            return {"status": "error", "message": f"證據 ID {evidence_id} 不存在"}
        except ImageError as exc:
            return {"status": "error", "message": f"圖片分析失敗：{exc}"}
        except Exception as exc:
            return {"status": "error", "message": str(exc)}

    @mcp.tool()
    def get_evidence(evidence_id: int) -> dict:
        """
        取得指定證據的 metadata（不含檔案內容）。

        Args:
            evidence_id: 證據 ID
        """
        try:
            with get_session(engine) as session:
                svc = EvidenceService(session)
                ev = svc.get_evidence(evidence_id)
            return {"status": "ok", "evidence": ev.model_dump(mode="json")}
        except EvidenceNotFoundError:
            return {"status": "error", "message": f"證據 ID {evidence_id} 不存在"}
        except Exception as exc:
            return {"status": "error", "message": str(exc)}

    @mcp.tool()
    def list_case_evidence(case_id: int) -> dict:
        """
        列出案件的所有證據（evidence_id、evidence_number、filename、file_type、status）。

        Args:
            case_id: 案件 ID
        """
        try:
            from legal_agent.database.repositories import EvidenceRepository
            with get_session(engine) as session:
                repo = EvidenceRepository(session)
                items = repo.list_by_case(case_id)
            return {
                "status": "ok",
                "case_id": case_id,
                "total": len(items),
                "evidence": [
                    {
                        "evidence_id": e.id,
                        "evidence_number": e.evidence_number,
                        "filename": e.filename,
                        "file_type": e.file_type,
                        "extraction_status": e.extraction_status,
                    }
                    for e in items
                ],
            }
        except Exception as exc:
            return {"status": "error", "message": str(exc)}
