# Database Design

SQLite database stored at `data/legal_agent.db`.

## Tables

### cases

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER PK | Auto-increment |
| case_number | TEXT UNIQUE | "CASE-0001" format |
| title | TEXT | Case title |
| case_type | TEXT | "CRIMINAL" or "CIVIL" |
| status | TEXT | "OPEN", "IN_PROGRESS", "CLOSED" |
| description | TEXT NULL | Case description |
| created_at | DATETIME | UTC timestamp |
| updated_at | DATETIME | UTC timestamp |

### evidence

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER PK | Auto-increment |
| case_id | INTEGER FK | → cases.id |
| evidence_number | TEXT | "E001" format, unique per case |
| filename | TEXT | Original filename (verbatim, never modified) |
| file_hash | TEXT UNIQUE | SHA-256 hex digest |
| file_type | TEXT | "PDF", "IMAGE", "OTHER" |
| extraction_status | TEXT | "PENDING", "EXTRACTED", "OCR_DONE", "REVIEWED" |
| created_at | DATETIME | UTC timestamp |

### timeline_events

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER PK | Auto-increment |
| case_id | INTEGER FK | → cases.id |
| event_date | DATETIME NULL | Event date (nullable if unknown) |
| description | TEXT | Event description |
| source_type | TEXT | "EVIDENCE", "USER_STATEMENT", "AI_INFERENCE", "UNCONFIRMED" |
| is_confirmed | BOOLEAN | Confirmed by user? |
| created_at | DATETIME | UTC timestamp |

### persons

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER PK | Auto-increment |
| case_id | INTEGER FK | → cases.id |
| name | TEXT | Full name |
| role | TEXT | "告訴人", "被告", "證人", etc. |
| contact_info | TEXT NULL | Address, phone, etc. |

### documents

| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER PK | Auto-increment |
| case_id | INTEGER FK | → cases.id |
| doc_type | TEXT | "告訴狀", "案件事實報告", etc. |
| filename | TEXT | Filename in documents/ subdirectory |
| version | INTEGER | Document version number |
| created_at | DATETIME | UTC timestamp |

## File Storage

The database stores metadata only. Actual files are stored on disk:

```
data/
├── legal_agent.db          ← SQLite database
└── cases/
    └── CASE-0001/
        ├── evidence/        ← Original files (read-only after import)
        ├── extracted/       ← Text extraction results (JSON)
        ├── analysis/        ← AI analysis results (JSON)
        └── documents/       ← Generated DOCX/PDF files
```
