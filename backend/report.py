import io
from xml.sax.saxutils import escape

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

def build_report(a: dict) -> bytes:
    styles = getSampleStyleSheet()
    def p(text, style="BodyText"):
        return Paragraph(escape(str(text)), styles[style])

    story = [p("Policy assessment report", "Title"), p(f"File: {a['filename']}"),
             p(f"Assessed: {a['created_at']:%d %b %Y}"),
             p("Checks written policy content only. It does not certify compliance."), Spacer(1, 12)]
    for r in a["results"]:
        story += [p(r["name"], "Heading2"), p(r["description"]),
                  p(f"AI rating: {r['ai_rating']}"), p(f"AI reason: {r['ai_reason']}"),
                  p(f"Evidence: {r['ai_evidence'] or 'None found'}")]
        if r["evidence_verified"] is False:
            story.append(p("Warning: this quote was not found in the document."))
        story += [p(f"Reviewer rating: {r['reviewer_rating']} ({r['review_status']})"),
                  p(f"Reviewer comment: {r['reviewer_comment'] or 'None'}")]
    out = io.BytesIO()
    SimpleDocTemplate(out, title="Policy assessment report").build(story)
    return out.getvalue()
