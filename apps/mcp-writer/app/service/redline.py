from __future__ import annotations
import difflib
import html
import re
from typing import Dict

CSS = """
<style>
.ins { color:#0b7a0b; font-weight:700; text-decoration:none; }
.del { color:#b00020; text-decoration:line-through; }
.eq  { color:inherit; }
pre { white-space:pre-wrap; }
.legend { font-size:.9em; color:#555; margin:8px 0 16px; }
</style>
"""


def _tokenize(txt: str, mode: str) -> list[str]:
    if mode == "semantic":
        # sentence/phrase first, then words
        sents = re.split(r"(?<=[\.;:!?])\s+", txt)
        out: list[str] = []
        for s in sents:
            out.extend(re.findall(r"\w+|\s+|\S", s))
        return out
    # token mode: split into words and punctuation while keeping spaces
    return re.findall(r"\w+|\s+|\S", txt)


def _render_diff(a: list[str], b: list[str]) -> str:
    sm = difflib.SequenceMatcher(a=a, b=b)
    out: list[str] = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            out.append("".join(html.escape(tok) for tok in a[i1:i2]))
        elif tag == "delete":
            out.append("<span class='del'>" + "".join(html.escape(tok) for tok in a[i1:i2]) + "</span>")
        elif tag == "insert":
            out.append("<span class='ins'>" + "".join(html.escape(tok) for tok in b[j1:j2]) + "</span>")
        elif tag == "replace":
            out.append("<span class='del'>" + "".join(html.escape(tok) for tok in a[i1:i2]) + "</span>")
            out.append("<span class='ins'>" + "".join(html.escape(tok) for tok in b[j1:j2]) + "</span>")
    return "".join(out)


def make_redline(base_text: str, amend_text: str, *, mode: str = "token") -> Dict[str, str]:
    """Return redline HTML with legend.

    Args:
        base_text: original version
        amend_text: amended version
        mode: 'token' or 'semantic'
    Return: { html, legend }
    """
    a = _tokenize(base_text or "", mode)
    b = _tokenize(amend_text or "", mode)
    body = _render_diff(a, b)
    legend = {
        "del": "Testo abrogato/modificato (barrato, rosso)",
        "ins": "Testo introdotto/modificato (grassetto, verde)",
    }
    html_out = CSS + f"<div class='legend'><b>Legenda:</b> <span class='del'>abrogato</span> / <span class='ins'>nuovo</span></div><pre>" + body + "</pre>"
    return {"html": html_out, "legend": legend}
