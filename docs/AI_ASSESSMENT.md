# AI Assessment

## Criteria and ratings

| Code | Requirement | What the AI looks for |
|---|---|---|
| a | Security owner | A named person or role responsible for information security. "IT handles security" is vague (Partly met). |
| b | Review frequency | How often the policy is reviewed. "Periodically" is Partly met. |
| c | Incident reporting | Staff must report incidents, and to whom. No recipient is Partly met. |
| d | Access control | Rules for passwords or other access controls. Only "use strong passwords" is Partly met. |
| e | Personal devices | How company data is handled on personal devices. A clear ban counts as Met. |

**Met:** clearly and sufficiently addressed. **Partly met:** addressed, but an important detail is missing or unclear. **Not met:** nothing relevant.

## Method

1. **Extraction:** TXT is decoded as UTF-8. PDF text is read with pypdf. A PDF with any page without text is rejected (no OCR).
2. **Request:** the system prompt (`backend/prompt.py`) holds the rating rules. The user message is JSON containing the five requirements (read from PostgreSQL) and the full document text.
3. **Groq call:** official SDK, model from `GROQ_MODEL` (default `openai/gpt-oss-20b`), strict JSON schema, temperature 0, 60 s timeout, one retry, 8000 maximum completion tokens.
4. **Output:** for each requirement: `requirement_id`, `rating`, `evidence`, `reason`.
5. **Validation:** Pydantic forbids extra fields and requires evidence for Met and Partly met and `null` for Not met. Each requirement must appear exactly once, and the response must have finished normally.
6. **Evidence check:** code confirms the quote exists in the text, ignoring whitespace. A quote that is not found is flagged to the reviewer, not discarded.

The project uses an existing LLM through an API. **No model is trained or fine-tuned.** Documents over 200,000 characters are rejected, never truncated; your Groq plan may allow less.

## Prompt design

A short system prompt states the role, treats the document as untrusted data, gives examples of partial wording and fixes the evidence rule. The exact text is in [prompt.py](../backend/prompt.py).

## Errors

| Situation | Status |
|---|---|
| Missing API key | 503 |
| Document too large | 413 |
| Rate limit | 429 |
| Timeout | 504 |
| Other Groq or connection error | 502 |
| Incomplete, invalid or wrong set of results | 502 |

Nothing is saved when any of these occurs.

## Human review

An LLM can misread context or overrate vague wording, so every result starts as `pending`.

- Choose a rating and save. The same rating as the AI sets `accepted`; a different one sets `overridden`.
- A comment is required to override (up to 2000 characters), and optional when accepting.
- Reviewer values are stored in `reviewer_rating`, `reviewer_comment` and `reviewed_at`. The `ai_*` columns are never updated.
- Saving again replaces the previous review; no history is kept.
- After all five are reviewed, a PDF report can be downloaded.
