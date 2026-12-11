"""
Codex CLI — Codex 專用的獨立 CLI 模組。

Codex 不支援 MCP protocol，透過 bash 呼叫此模組來使用相同的
DocxGenerator 和 evidence_exporter，與 MCP 路徑共用相同格式。

用法：
    python -m legal_agent.cli generate-docx --context draft_context.json
    python -m legal_agent.cli generate-scripts --case-dir ./data/cases/CASE-0001 --evidence evidence_rows.json

context JSON 格式與 MCP document_tools.py 完全相同。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from legal_agent.generators.docx_generator import (
    DocxGenerator,
    EvidenceRow,
    LegalDocContext,
    Party,
    Section,
)
from legal_agent.generators.evidence_exporter import generate_copy_scripts as _gen_scripts


# ---------------------------------------------------------------------------
# Shared helpers (mirror of document_tools.py — same JSON schema)
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Sub-commands
# ---------------------------------------------------------------------------

def cmd_generate_docx(args: argparse.Namespace) -> int:
    """
    generate-docx: 讀取 context JSON，呼叫 DocxGenerator.generate()，輸出 DOCX。

    context JSON 結構：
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
      "jurisdiction": "臺灣臺北地方檢察署",
      "output_path": "./output/刑事告訴狀.docx"   ← 可選；省略時輸出至當前目錄
    }
    """
    context_path = Path(args.context)
    if not context_path.exists():
        print(f"[ERROR] context JSON 不存在：{context_path}", file=sys.stderr)
        return 1

    try:
        ctx_dict = json.loads(context_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"[ERROR] context JSON 格式錯誤：{exc}", file=sys.stderr)
        return 1

    title = ctx_dict.get("title", "法律書狀")
    safe_title = title.replace("/", "").replace("\\", "").replace(" ", "_")

    # output_path: CLI --output > JSON field > 預設當前目錄
    if args.output:
        output_path = Path(args.output)
    elif ctx_dict.get("output_path"):
        output_path = Path(ctx_dict["output_path"])
    else:
        output_path = Path(f"{safe_title}.docx")

    try:
        complainant = _party_from_dict(ctx_dict.get("complainant", {}))
        defendant = _party_from_dict(ctx_dict.get("defendant", {}))
        sections = [_section_from_dict(s) for s in ctx_dict.get("sections", [])]
        evidence = [_evidence_row_from_dict(e) for e in ctx_dict.get("evidence", [])]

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
        result_path = gen.generate(ctx)

        print(f"[OK] DOCX 草稿已產生：{result_path}")
        print("草稿需使用者確認後才能視為正式文件。AI 產出不等同律師審閱。")
        return 0

    except Exception as exc:
        print(f"[ERROR] 產生 DOCX 失敗：{exc}", file=sys.stderr)
        return 1


def cmd_generate_scripts(args: argparse.Namespace) -> int:
    """
    generate-scripts: 讀取 evidence JSON，呼叫 generate_copy_scripts()。

    evidence JSON 為陣列，每個元素：
    {
      "exhibit_number": "附件一",
      "content": "告訴人噗浪帳號頁面截圖",
      "filename": "我的plurk帳號頁面.png",
      "label": "告訴人噗浪帳號",
      "description": "",
      "page_or_timestamp": ""
    }
    """
    case_dir = Path(args.case_dir)
    evidence_path = Path(args.evidence)

    if not evidence_path.exists():
        print(f"[ERROR] evidence JSON 不存在：{evidence_path}", file=sys.stderr)
        return 1

    try:
        rows_data = json.loads(evidence_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"[ERROR] evidence JSON 格式錯誤：{exc}", file=sys.stderr)
        return 1

    try:
        rows = [_evidence_row_from_dict(r) for r in rows_data]
        py_path, bat_path = _gen_scripts(rows, case_dir)
        with_file = sum(1 for r in rows if r.filename)

        print(f"[OK] 腳本已產生")
        print(f"     Python 腳本：{py_path}")
        print(f"     BAT 批次檔：{bat_path}")
        print(f"     含檔名的證物：{with_file}/{len(rows)} 件")
        return 0

    except Exception as exc:
        print(f"[ERROR] 產生腳本失敗：{exc}", file=sys.stderr)
        return 1


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="legal-agent",
        description="個人法律助理 CLI（Codex 專用）",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # generate-docx
    p_docx = sub.add_parser(
        "generate-docx",
        help="根據 context JSON 產生法律書狀 DOCX 草稿",
    )
    p_docx.add_argument(
        "--context",
        required=True,
        metavar="PATH",
        help="context JSON 檔案路徑（格式參見 document_tools.py context_json）",
    )
    p_docx.add_argument(
        "--output",
        metavar="PATH",
        help="DOCX 輸出路徑（可選；省略時由 JSON 的 output_path 決定，或輸出至當前目錄）",
    )

    # generate-scripts
    p_scripts = sub.add_parser(
        "generate-scripts",
        help="根據 evidence JSON 產生 copy_evidence.py 與 run_copy.bat",
    )
    p_scripts.add_argument(
        "--case-dir",
        required=True,
        metavar="PATH",
        help="案件根資料夾路徑（應包含 原始證物/ 子資料夾）",
    )
    p_scripts.add_argument(
        "--evidence",
        required=True,
        metavar="PATH",
        help="evidence rows JSON 陣列檔案路徑",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "generate-docx":
        sys.exit(cmd_generate_docx(args))
    elif args.command == "generate-scripts":
        sys.exit(cmd_generate_scripts(args))
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
