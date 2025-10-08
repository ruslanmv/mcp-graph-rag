from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple

from libs.common.schemas import Chunk, Locator


def valid_as_of(v_from: Optional[str], v_to: Optional[str], as_of: Optional[str]) -> bool:
    if not as_of:
        return True
    if v_from and v_from > as_of:
        return False
    if v_to and not (as_of < v_to):
        return False
    return True


def payload_to_chunk(payload: Dict[str, Any]) -> Chunk:
    return Chunk(
        chunk_id=payload.get("chunk_id") or payload.get("unit_id") or payload.get("id"),
        source_id=payload.get("source_id", "unknown"),
        article=payload.get("articolo"),
        clause=payload.get("clausola") or payload.get("clause"),
        text=payload.get("text", ""),
        score=float(payload.get("score", 0.0)),
        locators=[Locator(anchor=_mk_anchor(payload))] if _mk_anchor(payload) else [],
    )


def _mk_anchor(p: Dict[str, Any]) -> Optional[str]:
    art = p.get("articolo")
    comma = p.get("comma")
    claus = p.get("clausola") or p.get("clause")
    if art and comma:
        return f"art{art}.c{comma}"
    if art:
        return f"art{art}"
    if claus:
        return f"clausola{claus}"
    return None


def build_anchors(chunks: List[Chunk]) -> List[Locator]:
    out: List[Locator] = []
    for c in chunks:
        for loc in c.locators:
            if loc.anchor:
                out.append(loc)
    return out
