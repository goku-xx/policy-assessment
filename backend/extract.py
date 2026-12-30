import io

from pypdf import PdfReader

from llm import AppError

MAX_BYTES = 5 * 1024 * 1024
TYPES = {"pdf": "application/pdf", "txt": "text/plain"}

def extract(filename: str, mime: str, data: bytes) -> tuple[str, str]:
    ext = filename.rsplit(".", 1)[-1].lower()
    if TYPES.get(ext) != mime:
        raise AppError(415, "Upload a PDF or TXT file.")
    if len(data) > MAX_BYTES:
        raise AppError(413, "The file is larger than 5 MB.")
    if not data:
        raise AppError(422, "The file is empty.")
    if ext == "txt":
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise AppError(422, "The text file is not valid UTF-8.")
        if "\x00" in text:
            raise AppError(422, "The text file looks corrupted.")
    else:
        try:
            pages = [p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages]
        except Exception:
            raise AppError(422, "The PDF is corrupted or password protected.")
        # A page without text is probably a scan; rejecting it avoids silently skipping content.
        if not pages or not all(p.strip() for p in pages):
            raise AppError(422, "Some PDF pages have no readable text (scanned or blank). Upload a text-based PDF.")
        text = "\n".join(pages).replace("\x00", "")
    if not text.strip():
        raise AppError(422, "The file has no text.")
    return ext, text
