"""
DOCX document generator for ROC legal documents.

Formatting spec: .claude/skills/legal-case/references/document-principles.md §七
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


# ---------------------------------------------------------------------------
# Formatting constants  (document-principles.md §七)
# ---------------------------------------------------------------------------

FONT_TITLE_PT = 20   # 書狀名稱
FONT_H1_PT    = 15   # 第一階大標題（壹、）
FONT_H_PT     = 14   # 二至五階標題
FONT_BODY_PT  = 14   # 正文
FONT_NOTE_PT  = 10   # 腳註

FONT_CJK   = "標楷體"
FONT_LATIN = "Times New Roman"

# Heading numbering sequences
_L1 = ["壹", "貳", "參", "肆", "伍", "陸", "柒", "捌", "玖", "拾"]
_L2 = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十",
       "十一", "十二", "十三", "十四", "十五"]
_L3 = [f"({c})" for c in ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]]
_L4 = [f"{i}." for i in range(1, 31)]
_L5 = [f"({i})" for i in range(1, 31)]

_NUMBERING = [_L1, _L2, _L3, _L4, _L5]


# ---------------------------------------------------------------------------
# Data models for context
# ---------------------------------------------------------------------------

@dataclass
class Party:
    """告訴人 or 被告 info."""
    name: str
    id_number: str = ""          # 國民身分證統一編號
    gender: str = ""
    birth_date: str = ""         # 民國年月日
    occupation: str = ""
    address: str = ""
    postal_code: str = ""
    phone: str = ""
    email: str = ""
    note: str = ""               # e.g. "真實姓名待查" for unknown defendant


@dataclass
class EvidenceRow:
    """One row in 附表一."""
    exhibit_number: str          # e.g. 附件一
    content: str                 # 物證名稱與簡述（附表一「內容」欄）
    description: str = ""        # 敘述（備註）— optional
    filename: str = ""           # 原始證物資料夾內的原始檔名（含副檔名）
    label: str = ""              # 提交證物的短名稱，用於重命名檔案
                                 # e.g. filename="我的plurk帳號頁面.png", label="告訴人噗浪帳號"
                                 # → 提交證物/證物01_告訴人噗浪帳號.png
                                 # 若留空，自動從 content 擷取前 20 字
    page_or_timestamp: str = ""  # 頁碼 or 時間戳 — optional


@dataclass
class Section:
    """
    A content block.

    level == 0  → body paragraph (text may contain terms needing footnotes)
    level 1-5   → heading (auto-numbered by generator)
    level == -1 → raw paragraph, no numbering, no indent (e.g. 此致, 具狀人)

    footnotes: terms the court may not know — internet slang, platform jargon,
               industry-specific words, non-standard abbreviations.
               Do NOT add footnotes for legal terms (詐欺, 恐嚇, etc.) — the
               AI must write those correctly in the main text, not explain them
               in footnotes.

               Example:
               footnotes = {
                   "斗內": "直播平台上觀眾贈送虛擬禮物之行為，主播可換算為現金收入。",
                   "封鎖": "社群媒體功能，使用後雙方無法互相查看貼文或傳送訊息。",
               }
    """
    level: int
    text: str
    footnotes: dict[str, str] = field(default_factory=dict)


@dataclass
class LegalDocContext:
    """Full context passed to DocxGenerator.generate()."""
    title: str                            # 書狀名稱, e.g. 刑事告訴狀
    complainant: Party                    # 告訴人 / 原告
    defendant: Party                      # 被告
    sections: list[Section]               # document body
    evidence: list[EvidenceRow]           # 附表一 rows
    evidence_extra_columns: list[str] = field(default_factory=list)
    # Allowed values: "description", "filename", "page_or_timestamp"
    jurisdiction: str = ""               # 管轄地檢署 or 法院
    output_path: Optional[Path] = None   # if None, returned as bytes


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _set_font(run, size_pt: int, bold: bool = False, italic: bool = False) -> None:
    """Apply font settings to a run."""
    run.font.name = FONT_LATIN
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.italic = italic
    # CJK font via XML
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:eastAsia"), FONT_CJK)
    rFonts.set(qn("w:hint"), "eastAsia")


def _add_field(run, field_code: str) -> None:
    """Insert a Word field (PAGE / NUMPAGES) into a run."""
    fldChar_begin = OxmlElement("w:fldChar")
    fldChar_begin.set(qn("w:fldCharType"), "begin")

    instrText = OxmlElement("w:instrText")
    instrText.text = f" {field_code} "

    fldChar_end = OxmlElement("w:fldChar")
    fldChar_end.set(qn("w:fldCharType"), "end")

    run._r.append(fldChar_begin)
    run._r.append(instrText)
    run._r.append(fldChar_end)


def _para_set_spacing(para, before_pt: float = 0, after_pt: float = 6,
                      line_rule: str = "auto", line_val: int = 276) -> None:
    """Set paragraph spacing."""
    pPr = para._p.get_or_add_pPr()
    spacing = OxmlElement("w:spacing")
    spacing.set(qn("w:before"), str(int(before_pt * 20)))
    spacing.set(qn("w:after"), str(int(after_pt * 20)))
    spacing.set(qn("w:lineRule"), line_rule)
    spacing.set(qn("w:line"), str(line_val))
    # Remove existing spacing element
    existing = pPr.find(qn("w:spacing"))
    if existing is not None:
        pPr.remove(existing)
    pPr.append(spacing)


def _horizontal_rule(doc: Document) -> None:
    """Add a thin horizontal rule paragraph."""
    para = doc.add_paragraph()
    pPr = para._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "000000")
    pBdr.append(bottom)
    pPr.append(pBdr)
    _para_set_spacing(para, before_pt=0, after_pt=0)


# ---------------------------------------------------------------------------
# Generator
# ---------------------------------------------------------------------------

class DocxGenerator:
    """
    Generate ROC-compliant legal documents as DOCX.

    Formatting spec: document-principles.md §七
    """

    def __init__(self) -> None:
        self._heading_counters: list[int] = [0, 0, 0, 0, 0]
        self._footnote_registry: dict[str, int] = {}   # term → footnote number
        self._footnote_list: list[tuple[int, str, str]] = []  # (n, term, explanation)
        self._footnote_counter: int = 0

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate(self, ctx: LegalDocContext) -> Path:
        """
        Build the DOCX from context and write to ctx.output_path.

        Returns the output path.
        """
        self._heading_counters = [0, 0, 0, 0, 0]
        self._footnote_registry = {}
        self._footnote_list = []
        self._footnote_counter = 0

        doc = Document()
        self._configure_page(doc)
        self._add_page_numbers(doc)

        self._add_title(doc, ctx.title)
        self._add_party_table(doc, ctx.complainant, ctx.defendant)

        for sec in ctx.sections:
            self._add_section(doc, sec)

        if ctx.footnote_list:  # type: ignore[attr-defined] — populated during _add_section
            pass
        if self._footnote_list:
            self._add_footnote_section(doc)

        if ctx.evidence:
            self._add_evidence_table(doc, ctx.evidence, ctx.evidence_extra_columns)

        self._add_closing(doc, ctx.jurisdiction)
        self._add_disclaimer(doc)

        out = ctx.output_path or Path("output.docx")
        out.parent.mkdir(parents=True, exist_ok=True)
        doc.save(str(out))
        return out

    # ------------------------------------------------------------------
    # Page setup
    # ------------------------------------------------------------------

    def _configure_page(self, doc: Document) -> None:
        """A4, 2.5 cm margins."""
        for section in doc.sections:
            section.page_height = Cm(29.7)
            section.page_width  = Cm(21.0)
            section.top_margin    = Cm(2.5)
            section.bottom_margin = Cm(2.5)
            section.left_margin   = Cm(3.0)
            section.right_margin  = Cm(2.5)

    # ------------------------------------------------------------------
    # Page numbers: 第X頁/共Y頁
    # ------------------------------------------------------------------

    def _add_page_numbers(self, doc: Document) -> None:
        section = doc.sections[0]
        footer  = section.footer
        footer.is_linked_to_previous = False

        para = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
        para.clear()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        def _run(text: str) -> None:
            r = para.add_run(text)
            _set_font(r, FONT_BODY_PT)

        def _field_run(code: str) -> None:
            r = para.add_run()
            _add_field(r, code)
            _set_font(r, FONT_BODY_PT)

        _run("第 ")
        _field_run("PAGE")
        _run(" 頁 / 共 ")
        _field_run("NUMPAGES")
        _run(" 頁")

    # ------------------------------------------------------------------
    # Title  (20 pt, centred, bold)
    # ------------------------------------------------------------------

    def _add_title(self, doc: Document, title: str) -> None:
        para = doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _para_set_spacing(para, before_pt=12, after_pt=12)
        run = para.add_run(title)
        _set_font(run, FONT_TITLE_PT, bold=True)

    # ------------------------------------------------------------------
    # Party info table
    # ------------------------------------------------------------------

    def _add_party_table(self, doc: Document, complainant: Party, defendant: Party) -> None:
        """Two-column party information block."""

        def _party_block(label: str, p: Party) -> list[tuple[str, str]]:
            rows: list[tuple[str, str]] = [(label, "")]
            if p.name:
                rows.append(("姓名", p.name + (f"（{p.note}）" if p.note else "")))
            if p.id_number:
                rows.append(("國民身分證統一編號", p.id_number))
            elif label == "告訴人":
                rows.append(("國民身分證統一編號", "（請補充）"))
            if p.gender:
                rows.append(("性別", p.gender))
            if p.birth_date:
                rows.append(("出生年月日", p.birth_date))
            if p.occupation:
                rows.append(("職業", p.occupation))
            addr = f"（{p.postal_code}）{p.address}" if p.postal_code else p.address
            if addr.strip():
                rows.append(("住居所", addr))
            if p.phone:
                rows.append(("電話", p.phone))
            if p.email:
                rows.append(("電子郵件", p.email))
            if not p.id_number and not p.address and label == "被告":
                rows.append(("備註", "真實姓名及地址不詳，請調查"))
            return rows

        c_rows = _party_block("告訴人", complainant)
        d_rows = _party_block("被告", defendant)
        max_rows = max(len(c_rows), len(d_rows))

        # Pad shorter list
        while len(c_rows) < max_rows:
            c_rows.append(("", ""))
        while len(d_rows) < max_rows:
            d_rows.append(("", ""))

        tbl = doc.add_table(rows=max_rows, cols=4)
        tbl.style = "Table Grid"
        col_widths = [Cm(2.5), Cm(6.5), Cm(2.5), Cm(6.5)]

        for r_idx, (c_row, d_row) in enumerate(zip(c_rows, d_rows)):
            row = tbl.rows[r_idx]
            for c_idx, (width, text) in enumerate(
                zip(col_widths, [c_row[0], c_row[1], d_row[0], d_row[1]])
            ):
                cell = row.cells[c_idx]
                cell.width = width
                cell.text = text
                for para in cell.paragraphs:
                    for run in para.runs:
                        bold = c_idx in (0, 2) or r_idx == 0
                        _set_font(run, FONT_BODY_PT, bold=bold)

        doc.add_paragraph()  # spacer

    # ------------------------------------------------------------------
    # Section (heading or body)
    # ------------------------------------------------------------------

    def _add_section(self, doc: Document, sec: Section) -> None:
        if sec.level == 0:
            self._add_body(doc, sec.text, sec.footnotes)
        elif sec.level == -1:
            self._add_raw(doc, sec.text)
        else:
            self._add_heading(doc, sec.text, sec.level)

    def _add_heading(self, doc: Document, text: str, level: int) -> None:
        """Add a numbered heading at the given level (1–5)."""
        idx = level - 1
        # Increment this level, reset all deeper levels
        self._heading_counters[idx] += 1
        for deeper in range(idx + 1, 5):
            self._heading_counters[deeper] = 0

        seq = _NUMBERING[idx]
        num = seq[min(self._heading_counters[idx] - 1, len(seq) - 1)]

        # Format: "壹、標題" / "一、標題" / "(一) 標題" / "1. 標題" / "(1) 標題"
        separator = "、" if level <= 2 else " "
        full_text = f"{num}{separator}{text}"

        para = doc.add_paragraph()
        indent_cm = (level - 1) * 0.75
        if indent_cm:
            para.paragraph_format.left_indent = Cm(indent_cm)
        _para_set_spacing(para, before_pt=6, after_pt=3)

        size_pt = FONT_H1_PT if level == 1 else FONT_H_PT
        run = para.add_run(full_text)
        _set_font(run, size_pt, bold=True)

    def _add_body(self, doc: Document, text: str, footnotes: dict[str, str]) -> None:
        """Add a body paragraph, registering footnotes for any marked terms."""
        # Register new footnote terms
        for term, explanation in (footnotes or {}).items():
            if term not in self._footnote_registry:
                self._footnote_counter += 1
                n = self._footnote_counter
                self._footnote_registry[term] = n
                self._footnote_list.append((n, term, explanation))

        # Build paragraph — split on footnote terms and insert superscript markers
        para = doc.add_paragraph()
        para.paragraph_format.left_indent = Cm(0.75)
        _para_set_spacing(para, before_pt=0, after_pt=6)

        remaining = text
        # Build a combined pattern of all registered terms
        if self._footnote_registry:
            pattern = "|".join(re.escape(t) for t in self._footnote_registry)
            parts = re.split(f"({pattern})", remaining)
        else:
            parts = [remaining]

        for part in parts:
            if part in self._footnote_registry:
                # Term run
                r_term = para.add_run(part)
                _set_font(r_term, FONT_BODY_PT)
                # Superscript footnote number
                r_num = para.add_run(str(self._footnote_registry[part]))
                _set_font(r_num, 8)
                r_num.font.superscript = True
            else:
                r = para.add_run(part)
                _set_font(r, FONT_BODY_PT)

    def _add_raw(self, doc: Document, text: str) -> None:
        """Add a raw paragraph with no indent and no numbering (e.g. 此致、具狀人)."""
        para = doc.add_paragraph()
        _para_set_spacing(para, before_pt=6, after_pt=6)
        run = para.add_run(text)
        _set_font(run, FONT_BODY_PT)

    # ------------------------------------------------------------------
    # Footnote section  (collected at document end, before 附表一)
    # ------------------------------------------------------------------

    def _add_footnote_section(self, doc: Document) -> None:
        _horizontal_rule(doc)
        hdr = doc.add_paragraph()
        _para_set_spacing(hdr, before_pt=3, after_pt=3)
        r = hdr.add_run("腳註說明")
        _set_font(r, FONT_H_PT, bold=True)

        for n, term, explanation in self._footnote_list:
            para = doc.add_paragraph()
            _para_set_spacing(para, before_pt=0, after_pt=3)
            r_n = para.add_run(f"{n} ")
            _set_font(r_n, FONT_NOTE_PT)
            r_n.font.superscript = True
            r_term = para.add_run(f"{term}：")
            _set_font(r_term, FONT_NOTE_PT, bold=True)
            r_exp = para.add_run(explanation)
            _set_font(r_exp, FONT_NOTE_PT)

    # ------------------------------------------------------------------
    # 附表一: evidence table
    # ------------------------------------------------------------------

    def _add_evidence_table(
        self,
        doc: Document,
        evidence: list[EvidenceRow],
        extra_columns: list[str],
    ) -> None:
        """
        Add 附表一 (物證清單).

        Base columns: 編號, 內容
        Optional extra columns (via extra_columns list):
            "description"       → 敘述（備註）
            "filename"          → 檔案名稱
            "page_or_timestamp" → 頁碼/時間戳
        """
        doc.add_page_break()

        # Table caption
        caption = doc.add_paragraph()
        caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _para_set_spacing(caption, before_pt=6, after_pt=6)
        r = caption.add_run("附表一　物證清單")
        _set_font(r, FONT_H1_PT, bold=True)

        # Build column specs
        col_defs: list[tuple[str, str, Cm]] = [
            ("exhibit_number", "編號",   Cm(2.5)),
            ("content",        "內容",   Cm(8.0)),
        ]
        extra_specs = {
            "description":       ("description",       "敘述（備註）", Cm(5.5)),
            "filename":          ("filename",           "檔案名稱",     Cm(4.5)),
            "page_or_timestamp": ("page_or_timestamp",  "頁碼/時間戳",  Cm(3.0)),
        }
        for key in extra_columns:
            if key in extra_specs:
                col_defs.append(extra_specs[key])

        num_cols = len(col_defs)
        tbl = doc.add_table(rows=1 + len(evidence), cols=num_cols)
        tbl.style = "Table Grid"

        # Header row
        hdr_row = tbl.rows[0]
        for c_idx, (_, label, width) in enumerate(col_defs):
            cell = hdr_row.cells[c_idx]
            cell.width = width
            cell.text = label
            for para in cell.paragraphs:
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in para.runs:
                    _set_font(run, FONT_BODY_PT, bold=True)

        # Data rows
        for r_idx, ev in enumerate(evidence):
            row = tbl.rows[r_idx + 1]
            for c_idx, (attr, _, width) in enumerate(col_defs):
                cell = row.cells[c_idx]
                cell.width = width
                cell.text = getattr(ev, attr, "")
                for para in cell.paragraphs:
                    for run in para.runs:
                        _set_font(run, FONT_BODY_PT)

    # ------------------------------------------------------------------
    # Closing block  (此致 + 具狀人)
    # ------------------------------------------------------------------

    def _add_closing(self, doc: Document, jurisdiction: str) -> None:
        doc.add_paragraph()
        if jurisdiction:
            self._add_raw(doc, f"此致\n{jurisdiction}")
        self._add_raw(doc, "具狀人：_______________（簽名蓋章）")
        self._add_raw(doc, "中華民國　　　年　　月　　日")

    # ------------------------------------------------------------------
    # Mandatory disclaimer
    # ------------------------------------------------------------------

    def _add_disclaimer(self, doc: Document) -> None:
        _horizontal_rule(doc)
        para = doc.add_paragraph()
        _para_set_spacing(para, before_pt=3, after_pt=3)
        text = (
            "【重要聲明】\n"
            "本文件為人工智慧輔助產生之草稿，僅供參考。\n"
            "本文件尚未經過合格律師或法律專業人士審閱。\n"
            "正式遞交前，請務必諮詢合格法律專業人士，\n"
            "並依實際案件情形、訴訟程序及主管機關要求核對。"
        )
        run = para.add_run(text)
        _set_font(run, FONT_NOTE_PT, italic=True)
        run.font.color.rgb = RGBColor(0x80, 0x80, 0x80)
