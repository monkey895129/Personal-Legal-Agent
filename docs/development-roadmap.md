# Development Roadmap

## Milestone 1: Project Skeleton ✅

**Goal:** Clean, testable, extensible project foundation.

Deliverables:
- Python src-layout package with pyproject.toml
- Pydantic core models (Case, Evidence, TimelineEvent, Person, Document)
- SQLAlchemy ORM + Repository pattern + SQLite init
- CaseService (create, get, list) + directory creation
- EvidenceService (import, SHA-256, evidence numbering)
- PDFProcessor (text extraction via PyMuPDF)
- MCP server skeleton (10 tool stubs)
- Claude Code Skill (SKILL.md + 3 reference docs)
- pytest suite (all passing), ruff (zero errors)

---

## Milestone 2: Case & Evidence Management

**Goal:** Complete evidence pipeline from file import to text extraction.

Planned:
- PaddleOCR integration for image evidence
- Full PDF text extraction with page/coordinate tracking
- Evidence fact extraction and storage
- Timeline events (TimelineService)
- Evidence cross-reference (which facts come from which evidence)
- SHA-256 chain of custody report
- MCP tools: `import_evidence`, `read_pdf_evidence`, `get_evidence` fully implemented

---

## Milestone 3: Agent Workflow & MCP

**Goal:** Full Claude Code workflow via MCP tools.

Planned:
- All MCP tools fully implemented
- CaseService: update, close, archive
- TimelineService: add, edit, sort events
- MCP tool: `create_timeline_event`, `get_timeline`
- SKILL.md tested end-to-end with real case data
- MCP server registered in `.claude/settings.json`

---

## Milestone 4: Legal Research & Document Generation

**Goal:** Complete document generation pipeline.

Planned:
- 全國法規資料庫 integration (search statutes)
- 司法院裁判書 integration (search judgments)
- LegalResearchService fully implemented
- DocxGenerator with Word templates (告訴狀, 民事起訴狀)
- PDFGenerator via LibreOffice headless
- DocumentService: generate_case_report, generate_legal_document
- Document version management
- 地檢署 selection based on jurisdiction

---

## Milestone 5: Productization

**Goal:** From personal tool to multi-user product.

Planned:
- Case data isolation between users
- User authentication
- Data encryption at rest
- Audit log (every action logged)
- Export and deletion mechanism (GDPR-style)
- Security testing
- Evaluate: standalone CLI, Web UI, or both
- Privacy policy and data handling disclosure
