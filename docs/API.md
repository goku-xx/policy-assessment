# API Reference

## Endpoints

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
