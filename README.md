# Personal Legal Agent

遵守中華民國法律，協助台灣一般民眾處理刑事、民事案件的 AI 法律書狀助理。支援**證據整理、釐清追問、法條引用、書狀草擬**。

支援兩種 AI 工具：

| | [Claude Code](#方式一claude-code) | [Codex CLI](#方式二codex-cli) |
|---|---|---|
| AI 核心 | Anthropic Claude | OpenAI Codex |
| 指令檔 | `CLAUDE.md` | `AGENTS.md` |
| 書狀輸出 | MCP → `generate_legal_document` | bash → `python -m legal_agent.cli generate-docx` |
| 輸出格式 | 完全相同（python-docx） | 完全相同（python-docx） |

> **聲明**：本工具為 AI 輔助草稿工具，不提供法律建議。正式遞交文件前，請諮詢合格法律專業人士。

---

## 免責聲明

**使用本工具前，請務必閱讀並確認你已理解以下事項。**

### 本工具的定位

Personal Legal Agent 是一個以 AI 輔助非法律專業人士，依照中華民國書狀格式慣例**草擬**法律文書的工具。它的作用是降低格式門檻、幫助整理資訊，讓一般民眾更容易準備初稿，供後續諮詢律師或自行參考使用。

**本工具不是律師，不提供法律意見，不保證任何法律結果。**

### 明確排除責任

本工具的開發者、貢獻者及維護者，對下列情形**概不負任何責任**，包括但不限於：

| 情形 | 說明 |
|------|------|
| 告訴或訴訟未獲受理 | AI 草稿不保證符合特定機關的程序要求 |
| 敗訴或不起訴處分 | 訴訟結果取決於事實、證據與法院判斷，與本工具無關 |
| 書狀被退件或補正 | 格式、管轄、期限須由使用者自行核對確認 |
| 資訊錯誤或遺漏 | AI 可能產生不正確的法條引用、事實陳述或格式錯誤 |
| 超過告訴期限 | 法律期限由使用者自行負責確認與遵守 |
| 任何間接、直接、附隨損失 | 包含因使用本工具產生的時間、金錢或法律損失 |

### 你的責任

使用本工具即表示你理解並同意：

1. **所有輸出均為草稿**，正式遞交前必須由使用者自行核對，或委由合格律師審閱。
2. **本工具不建立律師委任關係**，AI 的任何回應不構成法律意見或法律諮詢。
3. **法律期限由你自行負責**，本工具不追蹤或提醒任何訴訟期限。
4. **使用風險由你自行承擔**，包括因依賴本工具產生的任何後果。

### 建議

在正式遞交任何書狀前，強烈建議：

- 諮詢合格律師確認書狀內容與訴訟策略
- 親自至地方檢察署或法院詢問程序與所需文件
- 確認管轄機關與告訴/訴訟期限

---

## 功能

- 批次讀取證據資料夾（圖片、PDF、Word）
- 自動提取事實、建立時間軸、分配證物/附件編號
- 以司法人員口吻釐清追問模糊或不足的資訊
- 評估罪名可行性，列出適用法條（附法規全名、條號、版本日期）
- 草擬刑事告訴狀、民事起訴狀、答辯狀、存證信函
- 產出 DOCX 書狀草稿 + 附表一/附件清單 + 提交證物複製腳本

---

## 安裝（共用）

無論使用哪種 AI 工具，都需要先完成以下安裝：

```bash
git clone <repo>
cd personal-legal-agent
pip install -e ".[dev]"
cp .env.example .env        # 填入 API 金鑰
```

---

## 方式一：Claude Code

使用 Anthropic Claude Code 作為 AI 核心。Agent 透過 MCP 工具直接產生 DOCX，使用者只需對話即可。

### 環境需求

- Python 3.12+
- [Claude Code](https://claude.ai/code)（`npm install -g @anthropic-ai/claude-code`）

### 啟動

```bash
cd personal-legal-agent
claude
```

Claude Code 啟動後會自動讀取 `CLAUDE.md` 操作規範，不需要額外設定。

### 對話操作

直接在對話框輸入案情，Agent 會自動執行完整流程：

**方式 A：提供證據資料夾路徑（推薦）**

```
我要提出刑事告訴。
證物資料夾：C:\Users\你的帳號\Desktop\證據\
發生的事情是：[用自己的話描述]
```

Agent 會自動讀取資料夾內的所有檔案並逐一分析。

**方式 B：直接描述案情**

```
我想提民事起訴，對方欠我錢不還，我有轉帳記錄和 LINE 對話截圖。
```

### 書狀輸出

書狀定稿後，Agent 透過 MCP 工具 `generate_legal_document` 自動產生 DOCX，不需要使用者手動執行任何指令。

輸出檔案儲存於 `data/cases/CASE-XXXX/documents/`。

---

## 方式二：Codex CLI

使用 OpenAI Codex CLI 作為 AI 核心。Codex 不支援 MCP protocol，書狀產生改由 bash 呼叫 Python CLI 完成，使用相同的 `DocxGenerator`，格式與 Claude Code 路徑完全一致。

### 環境需求

- Python 3.12+
- [Codex CLI](https://github.com/openai/codex)（`npm install -g @openai/codex`）

### 啟動

```bash
cd personal-legal-agent
codex
```

Codex 啟動後會自動讀取 `AGENTS.md` 操作規範，不需要額外設定。

### 對話操作

與 Claude Code 相同，直接描述案情即可。Agent 會執行相同的整理證據 → 釐清追問 → 引用條文 → 書狀草擬流程。

```
我要提出刑事告訴。
發生的事情是：[用自己的話描述]
```

### 書狀輸出

書狀定稿後，Codex 會依序執行以下步驟（由 Agent 操作，使用者確認即可）：

**Step 1 — 產生書狀 DOCX**

Agent 將書狀 context 寫入 `draft_context.json`，然後執行：

```bash
python -m legal_agent.cli generate-docx --context draft_context.json
```

`draft_context.json` 範例格式：

```json
{
  "title": "刑事告訴狀",
  "complainant": {
    "name": "王小明",
    "id_number": "A123456789",
    "address": "台北市中正區..."
  },
  "defendant": {
    "name": "李大華",
    "note": "真實姓名待查"
  },
  "sections": [
    {"level": 1, "text": "事實"},
    {"level": 0, "text": "民國113年3月1日...", "footnotes": {"斗內": "直播平台上觀眾贈送虛擬禮物之行為"}}
  ],
  "evidence": [
    {
      "exhibit_number": "附件一",
      "content": "告訴人臉書帳號頁面截圖",
      "filename": "我的臉書帳號頁面.png",
      "label": "告訴人臉書帳號"
    }
  ],
  "evidence_extra_columns": ["description"],
  "jurisdiction": "臺灣臺北地方檢察署",
  "output_path": "./data/cases/CASE-0001/documents/刑事告訴狀.docx"
}
```

**Step 2 — 產生提交證物腳本**

Agent 將附表一資料寫入 `evidence_rows.json`，然後執行：

```bash
python -m legal_agent.cli generate-scripts \
  --case-dir ./data/cases/CASE-0001 \
  --evidence evidence_rows.json
```

輸出：
- `copy_evidence.py` — 複製並重命名原始證物的 Python 腳本
- `run_copy.bat` — 一鍵執行的 Windows 批次檔

也可以直接使用安裝後的 entry point：

```bash
legal-agent generate-docx --context draft_context.json
legal-agent generate-scripts --case-dir ./data/cases/CASE-0001 --evidence evidence_rows.json
```

---

## 輸出物

每次完整流程結束後，Agent 產出：

| 輸出物 | 說明 |
|--------|------|
| 書狀草稿（DOCX） | 含強制免責聲明，標示為草稿 |
| 附表一 / 附件清單 | 依書狀首次引用順序排列的證物清單 |
| 提交腳本 | `copy_evidence.py` + `run_copy.bat`，將原始檔案依清單複製並重新命名 |

> 所有輸出均儲存於 `data/cases/CASE-XXXX/documents/`

---

## 術語規則

Agent 依書狀類型自動使用正確術語，全文鎖定不混用：

| 書狀類型 | 當事人 | 證據引用 | 清單 |
|---------|--------|---------|------|
| 刑事告訴狀 | 告訴人 / 被告 | 證物一、證物二之1 | 附表一（物證清單） |
| 民事起訴狀 | 原告 / 被告 | 附件一、附件二 | 附件清單 |
| 民事答辯狀 | 被告（即答辯人）/ 原告 | 附件一、附件二 | 附件清單 |

---

## 資料結構

```
data/
└── cases/
    └── CASE-0001/
        ├── evidence/     ← 原始證據（唯讀，不可修改）
        ├── extracted/    ← 文字擷取結果
        ├── analysis/     ← 事實標記與時間軸
        └── documents/    ← 書狀草稿輸出
```

---

## Skill 檔案結構

`.claude/skills/legal-case/` 下的 Skill 檔案由兩種工具共用（皆透過 file read 讀取）：

```
.claude/skills/legal-case/
├── SKILL.md                          ← 完整操作流程（主要進入點）
├── techniques/
│   └── judicial-questioning.md       ← 釐清追問口吻與問句
├── modes/
│   ├── case-intake.md                ← 新案件建立流程
│   └── evidence-intake.md            ← 證據收取與分析流程
└── references/
    ├── document-principles.md        ← 書狀撰寫核心規則
    ├── document-writing.md           ← 格式骨架與地檢署清單
    ├── interview-guide.md            ← 刑事/民事問題清單
    └── evidence-analysis.md          ← 證據標記規則
```

---

## 技術架構

| 項目 | Claude Code 路徑 | Codex CLI 路徑 |
|------|-----------------|---------------|
| AI 核心 | Claude Code（Anthropic） | Codex CLI（OpenAI） |
| 指令檔 | `CLAUDE.md` | `AGENTS.md` |
| Skill 檔案 | `.claude/skills/legal-case/`（共用） | `.claude/skills/legal-case/`（共用） |
| 書狀輸出介面 | MCP Server（`generate_legal_document`） | bash CLI（`legal_agent.cli`） |
| 底層產生器 | `DocxGenerator`（共用） | `DocxGenerator`（共用） |
| 資料庫 | SQLite + SQLAlchemy | — |
| PDF 解析 | PyMuPDF | PyMuPDF |
| 文件生成 | python-docx | python-docx |
| 測試 | pytest | pytest |
| Linting | Ruff | Ruff |

---

## 安全注意事項

- 原始證據（`data/cases/*/evidence/`）一律唯讀，不可修改
- `data/` 和 `.env` 已加入 `.gitignore`，不可提交案件資料
- API 金鑰與密鑰只存放於 `.env`
- 使用 AI 工具分析時，對話內容可能傳送至各自的雲端服務

---

## Milestone 狀態

| # | 名稱 | 狀態 |
|---|------|------|
| 1 | 專案骨架 | ✅ 完成 |
| 2 | 書狀草擬 + 釐清詢問 | 🔄 開發中 |
| 3 | 多格式證據分析（圖片、PDF、Word）| ⬜ 規劃中 |
| 4 | 法律研究輔助 | ⬜ 規劃中 |
| 5 | 產品化 | ⬜ 規劃中 |
