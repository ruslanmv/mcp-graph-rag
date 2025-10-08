from __future__ import annotations
from typing import Any, Dict, List
import html
import re


def _sentences(txt: str) -> List[str]:
    if not txt:
        return []
    # Simple sentence split (handles '.', '!', '?', and Italian terminators)
    parts = re.split(r"(?<=[\.!?])\s+", txt.strip())
    return [p.strip() for p in parts if p.strip()]


def _score_sentence(s: str, query_terms: List[str]) -> float:
    if not s:
        return 0.0
    bag = set(re.findall(r"\w+", s.lower()))
    if not bag:
        return 0.0
    return sum(1.0 for t in query_terms if t in bag) / max(1, len(query_terms) or 1)


def _best_sentences(chunks: List[Dict[str, Any]], max_sentences: int = 6) -> List[str]:
    # Rank sentences using chunk score as prior + lexical overlap to top tokens
    corpus = "\n".join(c.get("text", "") for c in chunks)
    top_terms = [t for t in re.findall(r"\w+", corpus.lower()) if len(t) > 3]
    top_terms = top_terms[:40]

    cands: List[tuple[float, str]] = []
    for ch in chunks:
        prior = float(ch.get("score", 0.5))
        for s in _sentences(ch.get("text", "")):
            sc = 0.65 * prior + 0.35 * _score_sentence(s, top_terms)
            cands.append((sc, s))
    cands.sort(key=lambda x: x[0], reverse=True)
    out: List[str] = []
    seen = set()
    for _, s in cands:
        k = s.lower()[:64]
        if k in seen:
            continue
        seen.add(k)
        out.append(s)
        if len(out) >= max_sentences:
            break
    return out


def draft_answer(context_chunks: List[Dict[str, Any]], subgraph: Dict[str, Any] | None = None, *, style: str = "concise", audience: str = "legal") -> Dict[str, Any]:
    """Heuristic extractive summarizer producing HTML with citations list.

    Returns: { html, citations:[{anchor,url?}], stats }
    """
    chunks = context_chunks[:]
    chunks.sort(key=lambda c: c.get("score", 0.0), reverse=True)
    top = chunks[:8]
    points = _best_sentences(top, max_sentences=6 if style == "concise" else 10)

    lis = "".join(f"<li>{html.escape(s)}</li>" for s in points)
    cites = []
    for ch in top:
        for loc in ch.get("locators", []) or []:
            cites.append({"anchor": getattr(loc, "anchor", None) or (loc.get("anchor") if isinstance(loc, dict) else None),
                          "url": getattr(loc, "url", None) or (loc.get("url") if isinstance(loc, dict) else None)})

    content = f"""
    <section class="answer">
      <h2>Sintesi</h2>
      <ul>{lis}</ul>
      <h3>Fonti</h3>
      <ol>
        {''.join(f'<li><code>{html.escape(c.get("anchor") or "")}</code>{" – <a href=\'"+html.escape(c.get("url")) +"\'>sorgente</a>" if c.get("url") else ""}</li>' for c in cites)}
      </ol>
    </section>
    """
    return {"html": content, "citations": cites, "stats": {"chunks_used": len(top)}}
