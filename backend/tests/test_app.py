import io, json, os
from types import SimpleNamespace as NS

os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/policy_test")  # tables are dropped
import groq, httpx, pytest
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

import db, llm, seed
from main import app

client = TestClient(app)
TEXT = "The CISO owns information security.\nThe policy is reviewed periodically."

@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    db.Base.metadata.drop_all(db.engine)
    seed.seed()
    monkeypatch.setenv("GROQ_API_KEY", "test")

def output():
    ids = [r["id"] for r in client.get("/api/requirements").json()]
    rows = [("Met", "The CISO owns  information security."), ("Partly met", "The policy is reviewed periodically."),
            ("Not met", None), ("Met", "Invented sentence."), ("Not met", None)]
    return [{"requirement_id": i, "rating": r, "evidence": e, "reason": "x"} for i, (r, e) in zip(ids, rows)]

def mock(monkeypatch, content=None, error=None, finish="stop"):
    def create(**_):
        if error:
            raise error
        body = content if content is not None else json.dumps({"results": output()})
        return NS(choices=[NS(finish_reason=finish, message=NS(content=body))])
    monkeypatch.setattr(llm, "Groq", lambda **_: NS(chat=NS(completions=NS(create=create))))

def upload(data=TEXT.encode(), name="p.txt", mime="text/plain"):
    return client.post("/api/analyze", files={"file": (name, data, mime)})

def pdf():
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for y, line in zip((800, 780), TEXT.split("\n")):
        c.drawString(50, y, line)
    c.save()
    return buf.getvalue()

def saved():
    with db.Session() as s:
        return s.query(db.Assessment).count()

@pytest.mark.parametrize("args", [(), (pdf(), "p.pdf", "application/pdf")], ids=["txt", "pdf"])
def test_analyze_ratings_and_evidence(monkeypatch, args):
    mock(monkeypatch)
    res = upload(*args)
    assert res.status_code == 200, res.text
    rows = res.json()["results"]
    assert {r["ai_rating"] for r in rows} == {"Met", "Partly met", "Not met"}
    assert [r["evidence_verified"] for r in rows] == [True, True, None, False, None]

def blank_pdf():
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.showPage()
    c.save()
    return buf.getvalue()

@pytest.mark.parametrize("data,name,mime,status", [
    (b"x", "p.docx", "text/plain", 415), (b"x", "p.pdf", "text/plain", 415), (b"", "p.txt", "text/plain", 422),
    (b"  \n", "p.txt", "text/plain", 422), (b"junk", "p.pdf", "application/pdf", 422),
    (blank_pdf(), "p.pdf", "application/pdf", 422), (b"a" * (5 * 1024 * 1024 + 1), "p.txt", "text/plain", 413),
    (b"a" * 200_001, "p.txt", "text/plain", 413),
], ids=["ext", "mime", "empty", "whitespace", "corrupt", "scanned", "over5mb", "toolong"])
def test_bad_files(data, name, mime, status):
    assert upload(data, name, mime).status_code == status
    assert saved() == 0

def test_missing_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY")
    assert upload().status_code == 503

REQ = httpx.Request("POST", "http://groq.test")
def http_error(cls, code):
    return cls("boom", response=httpx.Response(code, request=REQ), body=None)

@pytest.mark.parametrize("error,status", [
    (groq.APITimeoutError(request=REQ), 504), (groq.APIConnectionError(request=REQ), 502),
    (http_error(groq.RateLimitError, 429), 429), (http_error(groq.APIStatusError, 413), 413),
    (http_error(groq.InternalServerError, 500), 502),
], ids=["timeout", "connection", "rate", "large", "server"])
def test_groq_errors(monkeypatch, error, status):
    mock(monkeypatch, error=error)
    assert upload().status_code == status
    assert saved() == 0

@pytest.mark.parametrize("change", ["junk", "four", "duplicate", "bad_rating", "no_evidence", "cut_off"])
def test_invalid_output(monkeypatch, change):
    items = output()
    if change == "four": items.pop()
    if change == "duplicate": items[1]["requirement_id"] = items[0]["requirement_id"]
    if change == "bad_rating": items[0]["rating"] = "Maybe"
    if change == "no_evidence": items[0]["evidence"] = None
    content = "junk" if change == "junk" else json.dumps({"results": items})
    mock(monkeypatch, content, finish="length" if change == "cut_off" else "stop")
    assert upload().status_code == 502
    assert saved() == 0

def test_review_and_persistence(monkeypatch):
    mock(monkeypatch)
    a = upload().json()
    url = f"/api/assessment-results/{a['results'][0]['id']}/review"
    assert client.put(url, json={"rating": "Met"}).json()["review_status"] == "accepted"
    assert client.put(url, json={"rating": "Not met", "comment": " "}).status_code == 422
    assert client.put(url, json={"rating": "Bad"}).status_code == 422
    assert client.put("/api/assessment-results/999999/review", json={"rating": "Met"}).status_code == 404
    client.put(url, json={"rating": "Not met", "comment": "Owner is outdated"})
    r = client.get(f"/api/assessments/{a['id']}").json()["results"][0]
    assert (r["ai_rating"], r["reviewer_rating"], r["review_status"]) == ("Met", "Not met", "overridden")

def test_report_only_after_all_reviews(monkeypatch):
    mock(monkeypatch)
    a = upload().json()
    url = f"/api/assessments/{a['id']}/report"
    assert client.get(url).status_code == 409
    for r in a["results"]:
        client.put(f"/api/assessment-results/{r['id']}/review", json={"rating": r["ai_rating"], "comment": "<b> & ok"})
    res = client.get(url)
    assert res.status_code == 200 and res.content.startswith(b"%PDF")
