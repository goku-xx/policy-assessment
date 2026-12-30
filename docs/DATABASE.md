# Database

## Schema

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

## ER diagram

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

