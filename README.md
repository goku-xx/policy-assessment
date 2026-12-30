# AI-Powered Information Security Policy Assessment

## Project Overview

A web application that rates an Information Security Policy against five requirements using an LLM, then has a human accept or override each rating. It was built to make a first-pass policy review faster and more consistent. The AI supplies ratings, quotes and reasons; the reviewer makes the decision.

## Problem Statement

Manual policy review is slow, can vary between reviewers, and can miss absent or vague statements. This application checks the same five points every time and shows the evidence for each. It does not certify compliance.

## Project Objectives

- Identify missing or incomplete security statements.
- Show supporting evidence and a reason for each rating.
- Keep AI findings and human decisions separate.
- Persist assessments and reviews.

## Key Features

- PDF and TXT upload with drag-and-drop and validation
- Assessment against five requirements: Met, Partly met, Not met
- Evidence quotes checked against the document, with warnings
- Accept or override with comments, and review progress
- PDF report after all five reviews
- PostgreSQL persistence and a responsive interface

## Technology Stack

| Technology | Purpose |
|---|---|
| Next.js, React, TypeScript | Web pages |
| Tailwind CSS | Responsive styling |
| Python, FastAPI, Uvicorn | REST API and server |
| Pydantic | Request and model-output validation |
| SQLAlchemy, psycopg, PostgreSQL | Persistence |
| pypdf | PDF text extraction |
| Groq Python SDK | LLM access |
| ReportLab | PDF reports |
| pytest, ESLint | Tests and linting |

## Application Demo

**Watch the Application Demo:** https://www.loom.com/share/275b7ef1b2ee448f8b7b33d3c5f5263b

_Placeholder._ The video should show: introduction, upload, analysis, five results, evidence and reasons, an override with comment, reload showing the saved review, the PDF report, and optionally the rows in PostgreSQL.


## Screenshots

Click any screenshot to view it in full resolution.

### Launch Page
[![Launch Page](docs/screenshots/launchpage.png)](docs/screenshots/launchpage.png)

### AI Analysis

[![Analysis Page 1](docs/screenshots/analysepage1.png)](docs/screenshots/analysepage1.png)

[![Analysis Page 2](docs/screenshots/analysepage2.png)](docs/screenshots/analysepage2.png)

[![Analysis Page 3](docs/screenshots/analysepage3.png)](docs/screenshots/analysepage3.png)

### Database

[![PostgreSQL Requirements](docs/screenshots/postgrerequirements.png)](docs/screenshots/postgrerequirements.png)

[![Assessment Details](docs/screenshots/postgreassesementdetails.png)](docs/screenshots/postgreassesementdetails.png)

[![Assessment Results](docs/screenshots/postgreassessmentresults.png)](docs/screenshots/postgreassessmentresults.png)


## System Architecture

```mermaid
flowchart LR
  U([Human reviewer]) --> FE[Next.js frontend<br/>upload and results pages]
  FE -->|HTTP and JSON or multipart| API[FastAPI routes<br/>main.py]
  API --> EX[Document extraction<br/>extract.py, pypdf]
  API --> AS[Assessment service<br/>llm.py, prompt.py]
  AS -->|strict JSON schema| G[Groq API]
  API -->|SQLAlchemy| DB[(PostgreSQL)]
  API --> RP[PDF report<br/>report.py, ReportLab]
```

The browser talks only to FastAPI. The backend alone holds the Groq key and database access.


## Application Workflow

```mermaid
flowchart TD
  A[Choose PDF or TXT] --> B{Passes browser checks?}
  B -- No --> E1[Show error]
  B -- Yes --> C[POST /api/analyze]
  C --> D{Valid file with readable text?}
  D -- No --> E2[Return 413, 415 or 422]
  D -- Yes --> F{Five requirements seeded?}
  F -- No --> E3[Return 503]
  F -- Yes --> G[Call Groq]
  G --> H{Response complete and valid?}
  H -- No --> E4[Return 413, 429, 502, 503 or 504<br/>nothing saved]
  H -- Yes --> I[Verify quotes]
  I --> J[(Save assessment and five results)]
  J --> K[Show results page]
  K --> L[Reviewer saves a rating]
  L --> M{Differs from AI and no comment?}
  M -- Yes --> E5[Reject: comment required]
  M -- No --> N[(Save review)]
  N --> O{All five reviewed?}
  O -- No --> K
  O -- Yes --> P[Download PDF report]
```

A failed analysis saves nothing. Each review is saved separately.


## Assessment Criteria

| Code | Requirement | What the AI looks for |
|---|---|---|
| a | Security owner | A named person or role responsible for information security. "IT handles security" is vague (Partly met). |
| b | Review frequency | How often the policy is reviewed. "Periodically" is Partly met. |
| c | Incident reporting | Staff must report incidents, and to whom. No recipient is Partly met. |
| d | Access control | Rules for passwords or other access controls. Only "use strong passwords" is Partly met. |
| e | Personal devices | How company data is handled on personal devices. A clear ban counts as Met. |

**Met:** clearly and sufficiently addressed. **Partly met:** addressed, but an important detail is missing or unclear. **Not met:** nothing relevant.

## AI Assessment Methodology

1. **Extraction:** TXT is decoded as UTF-8. PDF text is read with pypdf. A PDF with any page without text is rejected (no OCR).
2. **Request:** the system prompt (`backend/prompt.py`) holds the rating rules. The user message is JSON containing the five requirements (read from PostgreSQL) and the full document text.
3. **Groq call:** official SDK, model from `GROQ_MODEL` (default `openai/gpt-oss-20b`), strict JSON schema, temperature 0, 60 s timeout, one retry, 8000 maximum completion tokens.
4. **Output:** for each requirement: `requirement_id`, `rating`, `evidence`, `reason`.
5. **Validation:** Pydantic forbids extra fields and requires evidence for Met and Partly met and `null` for Not met. Each requirement must appear exactly once, and the response must have finished normally.
6. **Evidence check:** code confirms the quote exists in the text, ignoring whitespace. A quote that is not found is flagged to the reviewer, not discarded.

The project uses an existing LLM through an API. **No model is trained or fine-tuned.** Documents over 200,000 characters are rejected, never truncated; your Groq plan may allow less.

### AI errors

| Situation | Status |
|---|---|
| Missing API key | 503 |
| Document too large | 413 |
| Rate limit | 429 |
| Timeout | 504 |
| Other Groq or connection error | 502 |
| Incomplete, invalid or wrong set of results | 502 |

Nothing is saved when any of these occurs.

### Sequence

```mermaid
sequenceDiagram
  actor U as Reviewer
  participant F as Frontend
  participant B as FastAPI
  participant E as Extraction
  participant D as PostgreSQL
  participant A as Assessment service
  participant G as Groq API
  U->>F: Upload policy
  F->>B: POST /api/analyze
  B->>E: extract(filename, type, bytes)
  E-->>B: Text
  B->>D: Read requirements
  D-->>B: Five requirements
  B->>A: assess(text, requirements)
  A->>G: Prompt, policy text, JSON schema
  G-->>A: Five ratings
  A-->>B: Validated items
  B->>B: Verify evidence quotes
  B->>D: Save in one transaction
  B-->>F: Assessment
  F->>F: Open /assessments/{id}
  F->>B: GET /api/assessments/{id}
  B->>D: Read assessment
  B-->>F: Results
  U->>F: Accept or override
  F->>B: PUT /api/assessment-results/{id}/review
  B->>D: Update reviewer columns
  B-->>F: Updated result
```

The successful path, from upload to review.


## Human-in-the-Loop Review

An LLM can misread context or overrate vague wording, so every result starts as `pending`.

- Choose a rating and save. The same rating as the AI sets `accepted`; a different one sets `overridden`.
- A comment is required to override (up to 2000 characters), and optional when accepting.
- Reviewer values are stored in `reviewer_rating`, `reviewer_comment` and `reviewed_at`. The `ai_*` columns are never updated.
- Saving again replaces the previous review; no history is kept.
- After all five are reviewed, a PDF report can be downloaded.

## Database Design

PostgreSQL through SQLAlchemy (`backend/db.py`). Tables are created by `python seed.py`, which also inserts the five requirements and is safe to rerun. There are no migrations. `PK` = primary key, `FK` = foreign key.

### requirements
The five fixed assessment criteria.

| Column | Type | Notes |
|---|---|---|
| id | INTEGER | PK, auto-increment |
| code | VARCHAR(1) | unique, a to e |
| name | VARCHAR | not null |
| description | VARCHAR | not null; sent to the model |
| created_at | TIMESTAMP | default now() |

### assessments
One row for each analysed document. The document itself and its text are not stored.

| Column | Type | Notes |
|---|---|---|
| id | INTEGER | PK, auto-increment |
| filename | VARCHAR | not null |
| file_type | VARCHAR | `pdf` or `txt` |
| status | VARCHAR | currently always `completed` |
| created_at | TIMESTAMP | default now() |

### assessment_results
AI finding and human review for each requirement.

| Column | Type | Notes |
|---|---|---|
| id | INTEGER | PK, auto-increment |
| assessment_id | INTEGER | FK to assessments.id, not null |
| requirement_id | INTEGER | FK to requirements.id, not null |
| ai_rating | VARCHAR | not null; Met, Partly met or Not met |
| ai_evidence | VARCHAR | nullable |
| ai_reason | VARCHAR | not null |
| evidence_verified | BOOLEAN | nullable (null when no evidence) |
| review_status | VARCHAR | not null; pending, accepted or overridden (default set by the app) |
| reviewer_rating | VARCHAR | nullable; same three values |
| reviewer_comment | VARCHAR | nullable |
| reviewed_at | TIMESTAMP | nullable; application local time |
| created_at | TIMESTAMP | default now() |

**Constraints:** check constraints on `ai_rating`, `reviewer_rating` and `review_status`; unique `(assessment_id, requirement_id)`. The rules linking review status to rating and comment are enforced by the API, not the database.

```mermaid
erDiagram
  requirements ||--o{ assessment_results : "is rated in"
  assessments ||--o{ assessment_results : contains
  requirements {
    integer id PK
    varchar code UK
    varchar name
    varchar description
    timestamp created_at
  }
  assessments {
    integer id PK
    varchar filename
    varchar file_type
    varchar status
    timestamp created_at
  }
  assessment_results {
    integer id PK
    integer assessment_id FK
    integer requirement_id FK
    varchar ai_rating
    varchar ai_evidence
    varchar ai_reason
    boolean evidence_verified
    varchar review_status
    varchar reviewer_rating
    varchar reviewer_comment
    timestamp reviewed_at
    timestamp created_at
  }
```

One assessment has five results, one for each requirement. `(assessment_id, requirement_id)` is unique.


## API Documentation

Base URL: `http://localhost:8000`. Interactive documentation: `/docs`. There is no authentication. Errors are `{"detail": "message"}`; FastAPI's own validation errors (422) return a list in `detail`.

| Method | Endpoint | Purpose | Request | Success response | Errors |
|---|---|---|---|---|---|
| GET | `/api/requirements` | List criteria | none | array of `{id, code, name, description}` | 500 |
| POST | `/api/analyze` | Analyse a policy | multipart field `file` (PDF or TXT, 5 MB maximum) | Assessment | 413, 415, 422, 429, 502, 503, 504 |
| GET | `/api/assessments/{assessment_id}` | Read an assessment | integer path ID | Assessment | 404, 422 |
| PUT | `/api/assessment-results/{result_id}/review` | Accept or override | `{"rating": "Met", "comment": ""}` | Result | 404, 422 |
| GET | `/api/assessments/{assessment_id}/report` | Download report | integer path ID | `application/pdf` attachment | 404, 409, 422 |

**Assessment:** `{id, filename, created_at, results: [Result x 5]}`

**Result:** `{id, code, name, description, ai_rating, ai_evidence, ai_reason, evidence_verified, review_status, reviewer_rating, reviewer_comment, reviewed_at}`

- `rating` must be `Met`, `Partly met` or `Not met`. `comment` is at most 2000 characters and required when overriding.
- 409: not all five results are reviewed.
- 415: wrong extension or MIME type. 422: empty, corrupted, scanned or non-UTF-8 file.
- Database failures are not handled specifically and return 500.

## Project Folder Structure

```
policy-assessment/
  backend/
    main.py            API routes and CORS
    db.py              models and database session
    seed.py            creates tables, inserts requirements
    extract.py         file validation and text extraction
    llm.py             Groq call, errors, output validation
    prompt.py          system prompt
    report.py          PDF report
    tests/test_app.py  backend tests
    requirements.txt, .env.example
  frontend/
    app/page.tsx                    upload page
    app/assessments/[id]/page.tsx   results and review page
    app/layout.tsx, app/globals.css shared layout and styles
    lib/api.ts                      API client and types
    AGENTS.md                       notes generated by Next.js for coding tools
    package.json and config files, .env.example
  docs/                documentation
  README.md, .gitignore
```

## Installation and Setup

### Prerequisites
Git, Python 3.10+, Node.js 20.9+, PostgreSQL, and a [Groq API key](https://console.groq.com/keys).

### Clone and create the databases
    git clone https://github.com/goku-xx/policy-assessment.git
    cd policy-assessment
    createdb -U postgres -h localhost policy
    createdb -U postgres -h localhost policy_test

`policy_test` is needed only for tests. On Windows, if `createdb` is not on PATH, use `& "C:\Program Files\PostgreSQL\<version>\bin\createdb.exe"`.

### Backend: Windows PowerShell
    cd backend
    py -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    Copy-Item .env.example .env
    notepad .env
    python seed.py
    uvicorn main:app --port 8000

### Backend: macOS/Linux
    cd backend
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env    # then edit it
    python seed.py
    uvicorn main:app --port 8000

### Frontend (second terminal)
    cd frontend
    cp .env.example .env.local     # PowerShell: Copy-Item .env.example .env.local
    npm install
    npm run dev

Copy an example file only once; copying again overwrites your values.

## Environment Variables

| Variable | File | Purpose | Placeholder |
|---|---|---|---|
| `GROQ_API_KEY` | backend/.env | Groq authentication | `your-key-here` |
| `GROQ_MODEL` | backend/.env | Model name (optional) | `openai/gpt-oss-20b` |
| `DATABASE_URL` | backend/.env | Database connection | `postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/policy` |
| `FRONTEND_URL` | backend/.env | Allowed CORS origin | `http://localhost:3000` |
| `NEXT_PUBLIC_API_BASE_URL` | frontend/.env.local | Backend URL (visible in the browser) | `http://localhost:8000` |
| `TEST_DATABASE_URL` | shell, optional | Test database; **its tables are dropped** | `postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/policy_test` |

## Running the Application

Frontend: http://localhost:3000. Backend: http://localhost:8000. API docs: http://localhost:8000/docs.
The backend root `/` returns "Not Found", which is expected.

## Testing

pytest with a mocked Groq client, against a real PostgreSQL test database.

PowerShell (set the password used by your PostgreSQL):

    cd backend
    $env:TEST_DATABASE_URL="postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/policy_test"
    python -m pytest

macOS/Linux:

    cd backend
    TEST_DATABASE_URL="postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/policy_test" python -m pytest

Frontend checks: `cd frontend`, then `npm run lint`, `npm run typecheck`, `npm run build`.

**Verified while writing this documentation:** 24 backend tests passed (PostgreSQL 16, mocked Groq).

**Covered:** valid TXT and PDF; ratings and unverified evidence; bad extension, MIME type, empty, corrupted, blank PDF and oversized input; missing key; Groq errors; invalid output; accept, override and invalid review; persistence; report blocked until all reviews are saved.

**Missing:** frontend and browser tests, automated tests with the real Groq API, encrypted PDF and non-UTF-8 cases, database failure, CORS, and report text content.

## Security Considerations

- **File validation:** extension, MIME type (as sent by the client) and 5 MB limit. The size check runs after the server has received the upload.
- **Secrets:** `.env` files are ignored by Git. Never put real values in `.env.example`; if a key is exposed, revoke it.
- **Database:** queries go through SQLAlchemy. Use a strong password and a least-privilege user outside local development. `db.py` has a `postgres:postgres` fallback for local use.
- **Confidential documents:** the full text is sent to Groq. Files and full text are not stored, but filenames, quoted sentences and comments are.
- **Prompt injection:** the prompt treats the document as untrusted. This reduces but does not remove the risk.
- **Output:** strict schema, Pydantic validation, evidence check and human review.

**This is not production-grade security.** There is no authentication, authorisation, rate limiting or audit trail, and assessment IDs are sequential, so anyone with access can read, review and download any assessment.

## Limitations

- Five fixed requirements; results depend on LLM quality and need human verification.
- Assesses written text, not whether the organisation complies.
- A verified quote proves the sentence exists, not that it supports the rating.
- PDF and TXT only; no OCR. PDF extraction can split words, so true quotes may show as unverified.
- The source document is not kept, so the reviewer needs their own copy.
- No assessment list or history page; an assessment is reopened through its `/assessments/{id}` address.
- The PDF report uses a basic font, so non-Latin scripts may not display.

## Future Enhancements

These are **not implemented**: assessment history, authentication and role-based access, review audit trail, OCR, DOCX support, more frameworks and criteria, policy version comparison, reviewer analytics, database migrations.

PDF report download is already implemented.

## Conclusion

The application shows a practical human-in-the-loop use of an LLM: structured, validated findings with evidence, and a reviewer who has the final say.

## Project Information

- **Project:** AI-Powered Information Security Policy Assessment
- **Context:** Junior AI Developer take-home assignment
- **GitHub:** https://github.com/goku-xx/policy-assessment.git
- **Loom demo:** https://www.loom.com/share/275b7ef1b2ee448f8b7b33d3c5f5263b

More detail: [Architecture](docs/ARCHITECTURE.md), [Database](docs/DATABASE.md), [API](docs/API.md), [AI assessment](docs/AI_ASSESSMENT.md), [Development](docs/DEVELOPMENT.md).
