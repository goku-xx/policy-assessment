import os
from datetime import datetime
from typing import Literal

from fastapi import FastAPI, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from db import Assessment, Requirement, Result, Session
from extract import MAX_BYTES, extract
from llm import AppError, assess
from report import build_report

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=[os.getenv("FRONTEND_URL", "http://localhost:3000")],
                   allow_methods=["GET", "POST", "PUT"], allow_headers=["Content-Type"])

@app.exception_handler(AppError)
def app_error(_: Request, e: AppError):
    return JSONResponse({"detail": e.message}, e.status)

class Review(BaseModel):
    rating: Literal["Met", "Partly met", "Not met"]
    comment: str = Field("", max_length=2000)

def result_json(r: Result) -> dict:
    fields = ("id", "ai_rating", "ai_evidence", "ai_reason", "evidence_verified", "review_status",
              "reviewer_rating", "reviewer_comment", "reviewed_at")
    q = r.requirement
    return {**{f: getattr(r, f) for f in fields}, "code": q.code, "name": q.name, "description": q.description}

def assessment_json(a: Assessment) -> dict:
    return {"id": a.id, "filename": a.filename, "created_at": a.created_at,
            "results": [result_json(r) for r in a.results]}

@app.get("/api/requirements")
def requirements():
    with Session() as s:
        return [{"id": r.id, "code": r.code, "name": r.name, "description": r.description}
                for r in s.query(Requirement).order_by(Requirement.code)]

@app.post("/api/analyze")
def analyze(file: UploadFile):
    name = file.filename or ""
    ext, text = extract(name, file.content_type or "", file.file.read(MAX_BYTES + 1))
    reqs = [{"requirement_id": r["id"], "description": r["description"]} for r in requirements()]
    if len(reqs) != 5:
        raise AppError(503, "Requirements are not seeded. Run: python seed.py")
    items = assess(text, reqs)
    squash = lambda t: "".join(t.split())
    haystack = squash(text)
    with Session.begin() as s:  # one transaction: all five results or nothing
        a = Assessment(filename=name, file_type=ext, status="completed", results=[
            Result(requirement_id=i.requirement_id, ai_rating=i.rating, ai_evidence=i.evidence, ai_reason=i.reason,
                   evidence_verified=None if i.evidence is None else squash(i.evidence) in haystack)
            for i in items])
        s.add(a)
        s.flush()
        for r in a.results:
            s.refresh(r)
        return assessment_json(a)

@app.get("/api/assessments/{assessment_id}")
def get_assessment(assessment_id: int):
    with Session() as s:
        a = s.get(Assessment, assessment_id)
        if not a:
            raise AppError(404, "Assessment not found.")
        return assessment_json(a)

@app.put("/api/assessment-results/{result_id}/review")
def review(result_id: int, body: Review):
    with Session.begin() as s:
        r = s.get(Result, result_id)
        if not r:
            raise AppError(404, "Result not found.")
        comment = body.comment.strip()
        overridden = body.rating != r.ai_rating
        if overridden and not comment:
            raise AppError(422, "Add a comment to override the AI rating.")
        r.review_status = "overridden" if overridden else "accepted"
        r.reviewer_rating, r.reviewer_comment = body.rating, comment or None
        r.reviewed_at = datetime.now()
        return result_json(r)

@app.get("/api/assessments/{assessment_id}/report")
def report(assessment_id: int):
    data = get_assessment(assessment_id)
    if any(r["review_status"] == "pending" for r in data["results"]):
        raise AppError(409, "Review all five requirements before downloading the report.")
    return Response(build_report(data), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="assessment-{assessment_id}.pdf"'})
