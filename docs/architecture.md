# System Architecture

## Overview

Personal Legal Agent uses a layered architecture where Claude Code is the AI core, MCP provides the tool interface, and Python services handle all data processing.

```
┌─────────────────────────────────────────────────────┐
│                  User (Claude Code CLI)              │
└───────────────────────┬─────────────────────────────┘
                        │ natural language
┌───────────────────────▼─────────────────────────────┐
│          Claude Code + Legal Case Skill              │
│         .claude/skills/legal-case/SKILL.md           │
│   (AI reasoning, case interview, document drafting)  │
└───────────────────────┬─────────────────────────────┘
                        │ MCP tool calls
┌───────────────────────▼─────────────────────────────┐
│              Python MCP Server                       │
│         src/legal_agent/mcp/server.py                │
│  Tools: create_case, import_evidence, get_timeline…  │
└───────────┬───────────────────────┬─────────────────┘
            │                       │
┌───────────▼──────────┐  ┌────────▼────────────────┐
│      Services        │  │      Processors          │
│  case_service.py     │  │  pdf_processor.py        │
│  evidence_service.py │  │  image_processor.py      │
│  timeline_service.py │  │  ocr_processor.py        │
│  document_service.py │  └─────────────────────────┘
└───────────┬──────────┘
            │
┌───────────▼──────────┐  ┌─────────────────────────┐
│      Database        │  │      Generators          │
│  SQLite + SQLAlchemy │  │  docx_generator.py       │
│  repositories.py     │  │  pdf_generator.py        │
└──────────────────────┘  └─────────────────────────┘
```

## Design Principles

1. **AI reasons, Python processes** — Claude handles analysis and drafting; Python handles file I/O, hashing, and document generation.
2. **Services ≠ MCP** — Services hold business logic. MCP tools are thin wrappers that call services.
3. **Repository pattern** — All DB queries go through repositories; services never query the DB directly.
4. **Pydantic ≠ ORM** — `core/models.py` (Pydantic) for domain logic; `database/models.py` (SQLAlchemy) for persistence.
5. **Immutable evidence** — Original files in `data/cases/*/evidence/` are never modified.
6. **Source tracking** — Every AI-stated fact must cite its evidence number and page.

## Data Flow: Evidence Import

```
User provides file path
    → MCP tool: import_evidence(case_id, file_path)
    → EvidenceService.import_evidence()
        → Compute SHA-256 hash
        → Check for duplicate (EvidenceRepository.get_by_hash)
        → Copy to data/cases/CASE-NNNN/evidence/ (original, untouched)
        → Assign evidence number E001...
        → Save metadata to DB
    → Return Evidence model
```

## Data Flow: Document Generation (Milestone 4)

```
User confirms case facts via SKILL.md workflow
    → MCP tool: generate_legal_document(case_id, doc_type)
    → DocumentService.generate_legal_document()
        → Load case + evidence from DB
        → DocxGenerator.generate(template, context)
            → Apply python-docx template
        → Save DOCX to data/cases/CASE-NNNN/documents/
    → User reviews and confirms
    → PDFGenerator.convert_docx_to_pdf() (optional)
```
