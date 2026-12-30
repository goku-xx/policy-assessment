# Development

## Setup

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

## Environment variables

| Variable | File | Purpose | Placeholder |
|---|---|---|---|
| `GROQ_API_KEY` | backend/.env | Groq authentication | `your-key-here` |
| `GROQ_MODEL` | backend/.env | Model name (optional) | `openai/gpt-oss-20b` |
| `DATABASE_URL` | backend/.env | Database connection | `postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/policy` |
| `FRONTEND_URL` | backend/.env | Allowed CORS origin | `http://localhost:3000` |
| `NEXT_PUBLIC_API_BASE_URL` | frontend/.env.local | Backend URL (visible in the browser) | `http://localhost:8000` |
| `TEST_DATABASE_URL` | shell, optional | Test database; **its tables are dropped** | `postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/policy_test` |

## Running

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

## Troubleshooting

| Problem | Fix |
|---|---|
| `&&` rejected in PowerShell | Run commands one line at a time |
| Activation blocked | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned` |
| Connection refused or timeout on 5432 | Check PostgreSQL is running and the port in `DATABASE_URL` |
| Password contains `@` or `#` | Encode as `%40` or `%23` |
| "Cannot reach the server" | Start the backend; check the API URL and `FRONTEND_URL` |
| Push blocked for a secret | Remove it from the commit and revoke the key |
