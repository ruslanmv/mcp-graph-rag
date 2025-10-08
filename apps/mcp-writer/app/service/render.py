from __future__ import annotations
import io
import os
import re
import time
from typing import Dict, Optional

from bs4 import BeautifulSoup
from docx import Document  # python-docx

from libs.clients.storage_client import Storage

try:
    from weasyprint import HTML  # type: ignore
    _WEASY = True
except Exception:
    _WEASY = False


def _slugify(title: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", title.strip()).strip("-") or f"doc-{int(time.time())}"


def _html_to_docx_bytes(html_str: str) -> bytes:
    doc = Document()
    soup = BeautifulSoup(html_str, "html.parser")
    # Very simple: add headings and paragraphs (strip tags)
    for el in soup.find_all(["h1", "h2", "h3", "p", "li"]):
        txt = el.get_text(" ", strip=True)
        if not txt:
            continue
        if el.name.startswith("h"):
            doc.add_heading(txt, level=int(el.name[1]))
        elif el.name == "li":
            doc.add_paragraph(f"• {txt}")
        else:
            doc.add_paragraph(txt)
    bio = io.BytesIO()
    doc.save(bio)
    return bio.getvalue()


def export_html_pdf(html: str, title: str) -> Dict[str, Optional[str]]:
    """Render HTML→PDF and upload HTML/PDF to S3 artifacts bucket.

    Returns: { html_url, pdf_url }
    """
    storage = Storage()
    base = _slugify(title or "output")

    # Upload HTML
    html_key = f"artifacts/{base}.html"
    storage.put_bytes(html_key, html.encode("utf-8"), content_type="text/html")
    html_url = storage.presign_get(html_key)

    # PDF via WeasyPrint if available
    pdf_url: Optional[str] = None
    if _WEASY:
        pdf_bytes = HTML(string=html).write_pdf()
        pdf_key = f"artifacts/{base}.pdf"
        storage.put_bytes(pdf_key, pdf_bytes, content_type="application/pdf")
        pdf_url = storage.presign_get(pdf_key)

    return {"html_url": html_url, "pdf_url": pdf_url}


def render_output(html: str, *, fmt: str = "pdf", title: str = "Documento") -> Dict[str, Optional[str]]:
    if fmt == "html":
        return export_html_pdf(html, title)
    elif fmt == "pdf":
        return export_html_pdf(html, title)
    elif fmt == "docx":
        storage = Storage()
        base = _slugify(title)
        b = _html_to_docx_bytes(html)
        key = f"artifacts/{base}.docx"
        storage.put_bytes(key, b, content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        return {"html_url": None, "pdf_url": storage.presign_get(key)}
    else:
        return export_html_pdf(html, title)
