"""
evidence_exporter.py

從附表一的 EvidenceRow 清單，自動產生：
  - copy_evidence.py   (複製 + 重命名腳本)
  - run_copy.bat       (一鍵執行 bat)

工作流程（重要）：
  1. 使用者先完成書狀，書狀決定哪些原始證物被引用
  2. 附表一只列書狀實際引用的證物（按首次引用順序）
  3. 本模組根據附表一產生腳本 → 只複製有引用的證物，不複製未用到的
  4. 腳本執行後：{case_dir}/提交證物/ 只含書狀中有引用的證物，依附表一順序命名

命名規則：
  - 格式：證物NN_{label}{.ext}（例：證物01_告訴人噗浪帳號.png）
  - 編號零補位 2 碼（01, 02 … 99），對應附表一的 exhibit_number 順序
  - label 若空白，自動從 content 取前 20 字（去除標點與空格）
  - 副檔名保留原始檔案的副檔名（大小寫統一小寫）

客製化備註：
  - EvidenceRow.description 中含「手動」或「⚠️」時，自動寫入腳本開頭警告區
  - 使用者亦可在附表一確認時，要求 Agent 加入特定的執行前提醒
"""

from __future__ import annotations

import re
from pathlib import Path

from legal_agent.generators.docx_generator import EvidenceRow

# 中文數字 → 阿拉伯數字（附件一 → 1）
_ZH_NUM = {
    "一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
    "六": 6, "七": 7, "八": 8, "九": 9, "十": 10,
    "十一": 11, "十二": 12, "十三": 13, "十四": 14, "十五": 15,
    "十六": 16, "十七": 17, "十八": 18, "十九": 19, "二十": 20,
    "二十一": 21, "二十二": 22, "二十三": 23, "二十四": 24, "二十五": 25,
    "二十六": 26, "二十七": 27, "二十八": 28, "二十九": 29, "三十": 30,
}

_PUNCT_RE = re.compile(r"[，。、；：「」『』【】《》\s\-_/\\]")


def _exhibit_seq(exhibit_number: str) -> int:
    """
    '附件一' → 1,  '附件十二' → 12.
    Falls back to position in list if parsing fails.
    """
    m = re.search(r"附件(.+)", exhibit_number.strip())
    if m:
        zh = m.group(1)
        if zh in _ZH_NUM:
            return _ZH_NUM[zh]
    return 0


def _safe_label(text: str, max_len: int = 20) -> str:
    """Clean a string for use as part of a filename."""
    cleaned = _PUNCT_RE.sub("", text)
    return cleaned[:max_len]


def _make_new_filename(seq: int, label: str, original: str) -> str:
    """
    Build the submission filename.
    e.g. seq=1, label="告訴人噗浪帳號", original="我的plurk帳號頁面.png"
    → "證物01_告訴人噗浪帳號.png"
    """
    ext = Path(original).suffix.lower()
    return f"證物{seq:02d}_{label}{ext}"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_copy_scripts(
    evidence: list[EvidenceRow],
    case_dir: Path,
    src_subdir: str = "原始證物",
    dst_subdir: str = "提交證物",
) -> tuple[Path, Path]:
    """
    Generate copy_evidence.py and run_copy.bat in case_dir.

    Parameters
    ----------
    evidence   : EvidenceRow list from 附表一 (only rows with filename are processed)
    case_dir   : root folder of the case (contains 原始證物/ and 提交證物/)
    src_subdir : name of the source subfolder (default: 原始證物)
    dst_subdir : name of the destination subfolder (default: 提交證物)

    Returns
    -------
    (python_script_path, bat_script_path)
    """
    case_dir = Path(case_dir)
    src_dir  = case_dir / src_subdir
    dst_dir  = case_dir / dst_subdir

    # Build mapping list — skip rows without a filename
    mappings: list[tuple[str, str]] = []   # (original_filename, new_filename)
    manual_notes: list[str] = []

    for idx, row in enumerate(evidence, start=1):
        if not row.filename:
            continue

        seq = _exhibit_seq(row.exhibit_number)
        if seq == 0:
            seq = idx  # fallback to list position

        label = row.label.strip() if row.label.strip() else _safe_label(row.content)
        if not label:
            label = f"證物{seq:02d}"

        new_name = _make_new_filename(seq, label, row.filename)
        mappings.append((row.filename, new_name))

        if row.description and "手動" in row.description:
            manual_notes.append(f"# ⚠️  {new_name}：{row.description}")

    # --- Generate copy_evidence.py ---
    py_lines: list[str] = [
        "# -*- coding: utf-8 -*-",
        "# 此腳本由 personal-legal-agent 自動產生",
        "# 根據附表一自動建立，請勿手動編輯 file_map（修改附表一後重新產生）",
        "",
    ]
    if manual_notes:
        py_lines += ["# 注意事項："] + manual_notes + [""]

    py_lines += [
        "import os",
        "import shutil",
        "",
        f'src_dir  = r"{src_dir}"',
        f'dst_dir  = r"{dst_dir}"',
        f'log_path = r"{case_dir / "copy_evidence_log.txt"}"',
        "",
        "lines = []",
        "",
        "def log(msg):",
        "    print(msg)",
        "    lines.append(msg)",
        "",
        "os.makedirs(dst_dir, exist_ok=True)",
        'log(f"目標資料夾：{dst_dir}")',
        "",
        f"# 共 {len(mappings)} 件證物",
        "file_map = [",
    ]

    for orig, new in mappings:
        # Align columns for readability
        orig_quoted = f'"{orig}"'
        new_quoted  = f'"{new}"'
        py_lines.append(f"    ({orig_quoted:<55} {new_quoted}),")

    py_lines += [
        "]",
        "",
        "success = []",
        "missing = []",
        "",
        "for src_name, dst_name in file_map:",
        "    src_path = os.path.join(src_dir, src_name)",
        "    dst_path = os.path.join(dst_dir, dst_name)",
        "    if os.path.exists(src_path):",
        "        shutil.copy2(src_path, dst_path)",
        "        success.append((src_name, dst_name))",
        '        log(f"[OK]      {src_name}  -->  {dst_name}")',
        "    else:",
        "        missing.append(src_name)",
        '        log(f"[MISSING] {src_name}")',
        "",
        'log("")',
        'log("=== 執行結果 ===")',
        f'log(f"成功複製：{{len(success)}}/{len(mappings)} 件")',
        'log(f"找不到檔案：{len(missing)} 件")',
        "if missing:",
        '    log("找不到的檔案：")',
        "    for f in missing:",
        '        log(f"  - {f}")',
        "",
        'with open(log_path, "w", encoding="utf-8") as fh:',
        "    for line in lines:",
        '        fh.write(line + "\\n")',
        "",
        'print("\\n完成。請查看 copy_evidence_log.txt 確認結果。")',
    ]

    py_path = case_dir / "copy_evidence.py"
    py_path.write_text("\n".join(py_lines), encoding="utf-8")

    # --- Generate run_copy.bat ---
    bat_lines = [
        "@echo off",
        "chcp 65001 >nul",
        'echo 開始複製並重命名證物...',
        'python "%~dp0copy_evidence.py"',
        "pause",
    ]
    bat_path = case_dir / "run_copy.bat"
    bat_path.write_text("\r\n".join(bat_lines), encoding="utf-8")

    return py_path, bat_path


# ---------------------------------------------------------------------------
# CLI helper (direct run: python evidence_exporter.py <case_dir>)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import json
    import sys

    if len(sys.argv) < 2:
        print("用法：python evidence_exporter.py <case_dir> [evidence_json]")
        sys.exit(1)

    _case_dir = Path(sys.argv[1])

    # Optionally load evidence from a JSON file
    if len(sys.argv) >= 3:
        with open(sys.argv[2], encoding="utf-8") as f:
            raw = json.load(f)
        _evidence = [EvidenceRow(**r) for r in raw]
    else:
        print("請提供 evidence JSON 檔案路徑作為第二個參數。")
        sys.exit(1)

    py_out, bat_out = generate_copy_scripts(_evidence, _case_dir)
    print(f"產生完成：\n  {py_out}\n  {bat_out}")
