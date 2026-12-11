"""MCP tools for document generation."""

from __future__ import annotations

import json
import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from sqlalchemy import Engine

from legal_agent.database.connection import get_session
from legal_agent.database.repositories import CaseRepository
from legal_agent.generators.docx_generator import (
    DocxGenerator,
    EvidenceRow,
    LegalDocContext,
    Party,
    Section,
)
from legal_agent.generators.evidence_exporter import generate_copy_scripts as _gen_scripts


def _party_from_dict(d: dict) -> Party:
    return Party(
        name=d.get("name", ""),
        id_number=d.get("id_number", ""),
        gender=d.get("gender", ""),
        birth_date=d.get("birth_date", ""),
        occupation=d.get("occupation", ""),
        address=d.get("address", ""),
        postal_code=d.get("postal_code", ""),
        phone=d.get("phone", ""),
        email=d.get("email", ""),
        note=d.get("note", ""),
    )


def _evidence_row_from_dict(d: dict) -> EvidenceRow:
    return EvidenceRow(
        exhibit_number=d.get("exhibit_number", ""),
        content=d.get("content", ""),
        description=d.get("description", ""),
        filename=d.get("filename", ""),
        label=d.get("label", ""),
        page_or_timestamp=d.get("page_or_timestamp", ""),
    )


def _section_from_dict(d: dict) -> Section:
    return Section(
        level=d.get("level", 0),
        text=d.get("text", ""),
        footnotes=d.get("footnotes", {}),
    )


def register(mcp: FastMCP, engine: Engine) -> None:

    @mcp.tool()
    def generate_legal_document(case_id: int, context_json: str) -> dict:
        """
        根據完整文件上下文產生法律書狀 DOCX 檔案。

        DOCX 儲存至案件的 documents/ 資料夾，回傳檔案路徑。
        草稿需使用者確認後才能視為正式文件。

        Args:
            case_id: 案件 ID
            context_json: JSON 字串，結構如下：
                {
                  "title": "刑事告訴狀",
                  "complainant": {"name": "...", "id_number": "...", ...},
                  "defendant": {"name": "...", "note": "真實姓名待查"},
                  "sections": [
                    {"level": 1, "text": "事實"},
                    {"level": 0, "text": "民國113年...", "footnotes": {"斗內": "..."}}
                  ],
                  "evidence": [
                    {"exhibit_number": "附件一", "content": "...", "filename": "...", "label": "..."}
                  ],
                  "evidence_extra_columns": ["description"],
                  "jurisdiction": "臺灣臺北地方檢察署"
                }

        Returns:
            {status, output_path, filename}
        """
        try:
            ctx_dict = json.loads(context_json)
        except json.JSONDecodeError as exc:
            return {"status": "error", "message": f"context_json 格式錯誤：{exc}"}

        try:
            with get_session(engine) as session:
                case_orm = CaseRepository(session).get_by_id(case_id)
            if case_orm is None:
                return {"status": "error", "message": f"案件 {case_id} 不存在"}

            data_dir = Path(os.environ.get("DATA_DIR", "./data"))
            doc_dir = data_dir / "cases" / case_orm.case_number / "documents"
            doc_dir.mkdir(parents=True, exist_ok=True)

            complainant = _party_from_dict(ctx_dict.get("complainant", {}))
            defendant = _party_from_dict(ctx_dict.get("defendant", {}))
            sections = [_section_from_dict(s) for s in ctx_dict.get("sections", [])]
            evidence = [_evidence_row_from_dict(e) for e in ctx_dict.get("evidence", [])]

            title = ctx_dict.get("title", "法律書狀")
            safe_title = title.replace("/", "").replace("\\", "").replace(" ", "_")
            output_path = doc_dir / f"{safe_title}.docx"

            ctx = LegalDocContext(
                title=title,
                complainant=complainant,
                defendant=defendant,
                sections=sections,
                evidence=evidence,
                evidence_extra_columns=ctx_dict.get("evidence_extra_columns", []),
                jurisdiction=ctx_dict.get("jurisdiction", ""),
                output_path=output_path,
            )

            gen = DocxGenerator()
            gen.generate(ctx)

            return {
                "status": "ok",
                "output_path": str(output_path),
                "filename": output_path.name,
                "message": "草稿已產生。請確認內容後再作為正式文件使用，AI 產出不等同律師審閱。",
            }

        except Exception as exc:
            return {"status": "error", "message": str(exc)}

    @mcp.tool()
    def generate_copy_scripts(case_dir: str, evidence_rows_json: str) -> dict:
        """
        根據附表一的證物清單，在案件資料夾中產生：
          - copy_evidence.py（複製並重命名腳本）
          - run_copy.bat（一鍵執行批次檔）

        只有在書狀中實際引用的證物（有 filename 的列）才會被複製。
        執行後 {case_dir}/提交證物/ 只含書狀中引用的證物，依附表一順序命名。

        Args:
            case_dir: 案件根資料夾路徑（應包含 原始證物/ 子資料夾）
            evidence_rows_json: JSON 陣列，每個元素：
                {
                  "exhibit_number": "附件一",
                  "content": "告訴人噗浪帳號頁面截圖",
                  "filename": "我的plurk帳號頁面.png",
                  "label": "告訴人噗浪帳號",
                  "description": "",
                  "page_or_timestamp": ""
                }

        Returns:
            {status, py_path, bat_path, total_with_file, total_rows}
        """
        try:
            rows_data = json.loads(evidence_rows_json)
        except json.JSONDecodeError as exc:
            return {"status": "error", "message": f"evidence_rows_json 格式錯誤：{exc}"}

        try:
            rows = [_evidence_row_from_dict(r) for r in rows_data]
            py_path, bat_path = _gen_scripts(rows, Path(case_dir))
            with_file = sum(1 for r in rows if r.filename)
            return {
                "status": "ok",
                "py_path": str(py_path),
                "bat_path": str(bat_path),
                "total_with_file": with_file,
                "total_rows": len(rows),
            }
        except Exception as exc:
            return {"status": "error", "message": str(exc)}

    @mcp.tool()
    def generate_case_report(case_id: int) -> dict:
        """
        產生案件事實整理報告 DOCX（列出案件基本資料與所有證據清單）。

        Args:
            case_id: 案件 ID
        """
        try:
            from legal_agent.database.repositories import EvidenceRepository

            with get_session(engine) as session:
                case_orm = CaseRepository(session).get_by_id(case_id)
                if case_orm is None:
                    return {"status": "error", "message": f"案件 {case_id} 不存在"}
                evidence_items = EvidenceRepository(session).list_by_case(case_id)

            data_dir = Path(os.environ.get("DATA_DIR", "./data"))
            doc_dir = data_dir / "cases" / case_orm.case_number / "documents"
            doc_dir.mkdir(parents=True, exist_ok=True)
            output_path = doc_dir / "案件整理報告.docx"

            sections = [
                Section(level=1, text="案件基本資料"),
                Section(level=0, text=f"案件編號：{case_orm.case_number}"),
                Section(level=0, text=f"案件標題：{case_orm.title}"),
                Section(level=0, text=f"案件類型：{case_orm.case_type}"),
                Section(level=0, text=f"案件狀態：{case_orm.status}"),
                Section(level=1, text="證據清單"),
            ]

            if evidence_items:
                for ev in evidence_items:
                    sections.append(Section(
                        level=0,
                        text=f"{ev.evidence_number}　{ev.filename}　（{ev.file_type}）",
                    ))
            else:
                sections.append(Section(level=0, text="尚未匯入任何證據。"))

            evidence_rows = [
                EvidenceRow(
                    exhibit_number=ev.evidence_number,
                    content=ev.filename,
                    description=ev.file_type,
                )
                for ev in evidence_items
            ]

            ctx = LegalDocContext(
                title="案件整理報告",
                complainant=Party(name="（待填）"),
                defendant=Party(name="（待填）"),
                sections=sections,
                evidence=evidence_rows,
                evidence_extra_columns=["description"],
                output_path=output_path,
            )

            gen = DocxGenerator()
            gen.generate(ctx)

            return {
                "status": "ok",
                "output_path": str(output_path),
                "filename": output_path.name,
                "evidence_count": len(evidence_items),
            }

        except Exception as exc:
            return {"status": "error", "message": str(exc)}
