# Policy Assessment
Upload an information security policy (PDF/TXT); an LLM rates five requirements and a reviewer accepts or
overrides each. It checks written content only and does not certify compliance.

```mermaid
flowchart LR
  UI[Next.js] --> API[FastAPI] --> DB[(PostgreSQL)]
  API --> Groq[Groq LLM]
```

## Ratings
Met: clear and sufficient. Partly met: an important detail is missing or vague. Not met: nothing relevant.
A clear ban on personal devices is Met. Met/Partly met need an exact sentence; code checks it ignoring whitespace.

## Database
`requirements`, `assessments`, `assessment_results` (see `backend/db.py`). AI and reviewer columns are separate,
so a review never overwrites the AI rating. A later review replaces the earlier one (no history).

## API
- `GET /api/requirements`
- `POST /api/analyze` (multipart `file`)
- `GET /api/assessments/{id}`
- `PUT /api/assessment-results/{id}/review` `{"rating": "...", "comment": "..."}`

## Setup
Needs Python 3.10+, Node 20.9+, PostgreSQL. With Docker:
`docker run -d --name policy-db -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=policy -p 5432:5432 postgres:16`
then `docker exec policy-db createdb -U postgres policy_test`.
Without Docker, create databases `policy` and `policy_test`.

macOS/Linux, terminal 1:

    cd backend
    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env      # then add your Groq key
    python seed.py
    uvicorn main:app --port 8000

Terminal 2:

    cd frontend
    cp .env.example .env.local
    npm install
    npm run dev

Windows PowerShell, terminal 1:

    cd backend
    py -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    Copy-Item .env.example .env
    python seed.py
    uvicorn main:app --port 8000

Terminal 2:

    cd frontend
    Copy-Item .env.example .env.local
    npm install
    npm run dev

## Environment variables
`GROQ_API_KEY`, `GROQ_MODEL`, `DATABASE_URL`, `FRONTEND_URL` (backend/.env); `NEXT_PUBLIC_API_BASE_URL`
(frontend/.env.local). Optional for tests: `TEST_DATABASE_URL` (its tables are dropped).

## Tests
`cd backend; python -m pytest` and `cd frontend; npm run lint; npm run typecheck; npm run build`.
Observed: 23 tests passed on PostgreSQL 16 with a mocked Groq; lint, type check and build passed.
**Not verified:** a real Groq call, and clicking through the UI in a browser.

## Security
Key stays in backend/.env (gitignored), CORS allows only the frontend, document text and keys are not logged
by the app, the policy is treated as untrusted data, and output is schema and Pydantic validated.
Prompt injection can still sway a rating, which is why a human reviews.

## Limitations
No authentication or review history. No OCR; PDFs with any blank page are rejected. PDF extraction can break
words, so true quotes may show as unverified. Limit of 200,000 characters (your Groq plan may allow far less).
A verified quote proves it exists, not that it supports the rating. The upload size check runs after the server
has received the file.

## With more time
Authentication, review history, migrations, OCR, an evaluation set of labelled policies.

## AI tools
Written with Claude (Anthropic). Checked by the automated tests and frontend checks above.
