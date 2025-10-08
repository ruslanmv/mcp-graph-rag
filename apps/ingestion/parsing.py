from __future__ import annotations
import io
import re
from datetime import datetime
from typing import Any, Dict, Tuple

try:
    from pdfminer.high_level import extract_text as pdf_extract
except Exception:  # optional dependency
    pdf_extract = None

try:
    import docx  # python-docx
except Exception:
    docx = None


NORM_HINTS = ("dl", "decreto", "legge", "norma", "d.l.", "d.lgs", "l.")
CONTR_HINTS = ("contratt", "accordo", "clausol", "capitolato")


def _guess_doc_type(name: str) -> str:
    ln = name.lower()
    if any(h in ln for h in CONTR_HINTS):
        return "CONTRATTO"
    if any(h in ln for h in NORM_HINTS):
        return "NORMA"
    return "NORMA"  # default to normative


def _extract_title_and_date(text: str) -> Tuple[str, str | None]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    title = lines[0][:200] if lines else "Documento"
    # find a date like 12/03/2024 or 2024-03-12 or 12 marzo 2024 (basic)
    date_rx = re.compile(r"(\d{1,2}[\-/]\d{1,2}[\-/]\d{2,4}|\d{4}-\d{2}-\d{2})")
    m = date_rx.search(text)
    as_of = None
    if m:
        try:
            s = m.group(1)
            for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y", "%d-%m-%y"):
                try:
                    as_of = datetime.strptime(s, fmt).date().isoformat()
                    break
                except Exception:
                    pass
        except Exception:
            pass
    return title, as_of


def parse_document(raw: bytes, filename: str) -> Tuple[Dict[str, Any], str]:
    """Parse raw bytes to text and return (meta, text).

    meta keys: doc_id, title, doc_type, as_of, filename
    """
    name = filename.lower()
    text = ""

    if name.endswith((".txt", ".md")):
        text = raw.decode("utf-8", errors="ignore")
    elif name.endswith(".pdf") and pdf_extract:
        try:
            text = pdf_extract(io.BytesIO(raw))
        except Exception:
            text = ""
    elif name.endswith(".docx") and docx:
        try:
            d = docx.Document(io.BytesIO(raw))  # type: ignore
            text = "\n".join(p.text for p in d.paragraphs)
        except Exception:
            text = ""

    if not text:
        text = "(parsing failed)"

    title, as_of = _extract_title_and_date(text)
    doc_type = _guess_doc_type(filename)

    # a stable id – based on filename; callers may override
    doc_id = re.sub(r"[^a-zA-Z0-9_-]", "_", filename)

    meta: Dict[str, Any] = {
        "doc_id": f"doc:{doc_id}",
        "filename": filename,
        "title": title,
        "doc_type": doc_type,
        "as_of": as_of,
    }
    return meta, text
