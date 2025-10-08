from __future__ import annotations
import re
from typing import Any, Dict, List

# Heuristics for splitting normative and contractual documents into units.
# Preference order: Articolo/Comma → Clausola → Fallback fixed-size.

ARTICLE_RX = re.compile(r"^(?:Articolo|Art\.|Art)\s*(\d+[\w\-]?)\b", re.IGNORECASE)
COMMA_RX = re.compile(r"\b(?:comma|co\.)\s*(\d+[\w\-]?)\b", re.IGNORECASE)
CLAUSOLA_RX = re.compile(r"^(?:Clausola|Articolo)\s*(\d+[\w\-]?)\b", re.IGNORECASE)

TARGET_CHARS = 2800  # ~800-900 tokens
OVERLAP_CHARS = 300


def _normalize_lines(text: str) -> List[str]:
    return [ln.rstrip() for ln in text.splitlines()]


def _mk_unit_id(meta: Dict[str, Any], typ: str, num: str, comma: str | None = None) -> str:
    if comma:
        return f"{meta['doc_id']}:{typ}:{num}:{comma}"
    return f"{meta['doc_id']}:{typ}:{num}"


def split_into_units(text: str, meta: Dict[str, Any]) -> List[Dict[str, Any]]:
    units: List[Dict[str, Any]] = []
    lines = _normalize_lines(text)

    # 1) Try Normativa: Articolo → Comma
    anchors: List[Dict[str, Any]] = []
    cur_art: Dict[str, Any] | None = None
    buf: List[str] = []

    def flush_article():
        nonlocal buf, cur_art
        if cur_art is None:
            return
        art_text = "\n".join(buf).strip()
        if art_text:
            u = {
                "unit_id": _mk_unit_id(meta, "ARTICOLO", cur_art["num"]),
                "unit_type": "ARTICOLO",
                "articolo": cur_art["num"],
                "text": art_text,
                "valid_from": meta.get("as_of"),
                "valid_to": None,
            }
            units.append(u)
        buf = []

    for ln in lines:
        m = ARTICLE_RX.match(ln)
        if m:
            # new article starts
            flush_article()
            cur_art = {"num": m.group(1)}
            buf = [ln]
        else:
            buf.append(ln)
    flush_article()

    # 1a) If articles found, also split commas within each article
    if units:
        with_commas: List[Dict[str, Any]] = []
        for u in units:
            parts = re.split(r"(?=\b(?:comma|co\.)\s*\d+)", u["text"], flags=re.IGNORECASE)
            if len(parts) <= 1:
                with_commas.append(u)
                continue
            # First part may carry article header
            prefix = parts[0].strip()
            if prefix:
                with_commas.append(u | {"text": prefix})
            for p in parts[1:]:
                cm = COMMA_RX.search(p)
                num = cm.group(1) if cm else "1"
                with_commas.append({
                    "unit_id": _mk_unit_id(meta, "COMMA", u["articolo"], num),
                    "unit_type": "COMMA",
                    "articolo": u["articolo"],
                    "comma": num,
                    "text": p.strip(),
                    "valid_from": u.get("valid_from"),
                    "valid_to": None,
                })
        units = with_commas
        return units

    # 2) Try Contract: Clausola/Articolo
    blocks: List[Dict[str, Any]] = []
    cur: Dict[str, Any] | None = None
    buf = []
    for ln in lines:
        m = CLAUSOLA_RX.match(ln)
        if m:
            if cur and buf:
                cur["text"] = "\n".join(buf).strip()
                blocks.append(cur)
            cur = {
                "unit_id": _mk_unit_id(meta, "CLAUSOLA", m.group(1)),
                "unit_type": "CLAUSOLA",
                "clausola": m.group(1),
                "valid_from": meta.get("as_of"),
                "valid_to": None,
            }
            buf = [ln]
        else:
            buf.append(ln)
    if cur:
        cur["text"] = "\n".join(buf).strip()
        blocks.append(cur)
    if blocks:
        return blocks

    # 3) Fallback: fixed-size character windows with overlap
    txt = "\n".join(lines)
    start = 0
    while start < len(txt):
        end = min(len(txt), start + TARGET_CHARS)
        chunk = txt[start:end]
        units.append({
            "unit_id": f"{meta['doc_id']}:CHUNK:{start}-{end}",
            "unit_type": "CHUNK",
            "text": chunk,
            "valid_from": meta.get("as_of"),
            "valid_to": None,
        })
        if end == len(txt):
            break
        start = max(end - OVERLAP_CHARS, start + 1)
    return units
