import json
import os
from typing import Literal

import groq
from groq import Groq
from pydantic import BaseModel, ConfigDict, Field, model_validator

from prompt import SYSTEM_PROMPT

MAX_CHARS = 200_000

class AppError(Exception):
    def __init__(self, status: int, message: str):
        self.status, self.message = status, message

class Item(BaseModel):
    model_config = ConfigDict(extra="forbid")
    requirement_id: int
    rating: Literal["Met", "Partly met", "Not met"]
    evidence: str | None
    reason: str = Field(min_length=1)

    @model_validator(mode="after")
    def evidence_matches_rating(self):
        if (self.rating == "Not met") != (self.evidence is None):
            raise ValueError("evidence must be null only for Not met")
        if self.evidence is not None and not self.evidence.strip():
            raise ValueError("evidence is blank")
        return self

class Output(BaseModel):
    model_config = ConfigDict(extra="forbid")
    results: list[Item]

def strict_schema() -> dict:
    props = {
        "requirement_id": {"type": "integer"},
        "rating": {"type": "string", "enum": ["Met", "Partly met", "Not met"]},
        "evidence": {"type": ["string", "null"]},
        "reason": {"type": "string"},
    }
    def obj(p):
        return {"type": "object", "properties": p, "required": list(p), "additionalProperties": False}
    return obj({"results": {"type": "array", "items": obj(props)}})

def assess(text: str, requirements: list[dict]) -> list[Item]:
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise AppError(503, "The server has no Groq API key. Add GROQ_API_KEY to backend/.env.")
    if len(text) > MAX_CHARS:
        raise AppError(413, "The document is too large for the model. Upload a shorter policy.")
    try:
        response = Groq(api_key=key, timeout=60, max_retries=1).chat.completions.create(
            model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": json.dumps({"requirements": requirements, "policy_document": text})},
            ],
            response_format={"type": "json_schema", "json_schema": {"name": "assessment", "strict": True, "schema": strict_schema()}},
            temperature=0,
            max_completion_tokens=8000,
        )
    except groq.APITimeoutError:
        raise AppError(504, "The model took too long to respond. Try again.")
    except groq.RateLimitError:
        raise AppError(429, "The model rate limit was reached. Wait a minute and try again.")
    except groq.APIStatusError as e:
        if e.status_code == 413 or "context_length" in str(e.body):
            raise AppError(413, "The document is too large for the model or your Groq plan.")
        raise AppError(502, f"The model service returned an error (HTTP {e.status_code}).")
    except groq.APIError:
        raise AppError(502, "Could not reach the model service.")

    choice = response.choices[0]
    if choice.finish_reason != "stop":
        raise AppError(502, "The model response was incomplete. Nothing was saved.")
    try:
        items = Output.model_validate_json(choice.message.content or "").results
    except ValueError:
        raise AppError(502, "The model returned invalid output. Nothing was saved.")
    if sorted(i.requirement_id for i in items) != sorted(r["requirement_id"] for r in requirements):
        raise AppError(502, "The model did not rate each requirement exactly once. Nothing was saved.")
    return items
