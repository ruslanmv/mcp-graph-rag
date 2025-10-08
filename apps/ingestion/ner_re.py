from __future__ import annotations
import re
from typing import Any, Dict, List, Tuple

# Regexes for Italian normative language
ART_REF_RX = re.compile(r"\bart(?:icolo|\.|)\s*(\d+[\w\-]?)\b", re.IGNORECASE)
ABROGA_RX = re.compile(r"\babrog(a|ato|ata|ano|ate|ate|azion)\w*\b", re.IGNORECASE)
MODIFICA_RX = re.compile(r"\bmodific(a|he|ato|ata|ano|azioni|a\s+come)\b", re.IGNORECASE)
CITA_NORMA_RX = re.compile(r"\b(?:D\.L\.|DL|D\.Lgs\.|D\.Lgs|Legge|L\.)\s*(?:n\.|n°|num\.|)\s*([0-9]{1,4})\s*(?:/|del\s*)\s*([0-9]{2,4})\b", re.IGNORECASE)
CLAUSOLA_REF_RX = re.compile(r"\bclausol[a|e]\s*(\d+[\w\-]?)\b", re.IGNORECASE)
IMPATTA_RX = re.compile(r"\bimpatt(a|a\s+su|a\s+sul|si\s+applica\s+su|si\s+riferisce\s+a)\b", re.IGNORECASE)


def _doc_entity(meta: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": meta["doc_id"],
        "type": meta.get("doc_type", "NORMA"),
        "props": {
            "title": meta.get("title"),
            "as_of": meta.get("as_of"),
            "filename": meta.get("filename"),
            "source_uri": meta.get("source_uri"),
        },
    }


def extract_entities_relations(units: List[Dict[str, Any]], meta: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Return (entities, relations) from unitized text.

    Entities use types in {NORMA, CONTRATTO, ARTICOLO, COMMA, CLAUSOLA}.
    Relations use types in {CONTAINS, ABROGA, MODIFICA, CITA, IMPATTA_SU}.
    """
    ents: List[Dict[str, Any]] = []
    rels: List[Dict[str, Any]] = []

    # Document entity
    ents.append(_doc_entity(meta))

    # Unit entities
    for u in units:
        typ = u["unit_type"].upper()
        node_type = "ARTICOLO" if typ in {"ARTICOLO", "COMMA"} else ("CLAUSOLA" if typ == "CLAUSOLA" else typ)
        ent = {
            "id": u["unit_id"],
            "type": node_type,
            "props": {
                "doc_id": meta["doc_id"],
                "articolo": u.get("articolo"),
                "comma": u.get("comma"),
                "clausola": u.get("clausola"),
                "text": u.get("text", "")[:4000],  # cap for safety
                "valid_from": u.get("valid_from"),
                "valid_to": u.get("valid_to"),
            },
        }
        ents.append(ent)

    # Local cross‑refs inside each unit
    unit_ids = {u["unit_id"] for u in units}

    for u in units:
        text = u.get("text", "")
        # ABROGA/MODIFICA referencing another article number inside same doc
        art_refs = [m.group(1) for m in ART_REF_RX.finditer(text)]
        if art_refs:
            for tgt in art_refs:
                end_id = f"{meta['doc_id']}:ARTICOLO:{tgt}"
                if ABROGA_RX.search(text):
                    rels.append({
                        "type": "ABROGA",
                        "start_id": u["unit_id"],
                        "end_id": end_id,
                        "props": {"valid_from": meta.get("as_of"), "valid_to": None},
                    })
                if MODIFICA_RX.search(text):
                    rels.append({
                        "type": "MODIFICA",
                        "start_id": u["unit_id"],
                        "end_id": end_id,
                        "props": {"valid_from": meta.get("as_of"), "valid_to": None},
                    })

        # External normative citation
        for m in CITA_NORMA_RX.finditer(text):
            num, year = m.group(1), m.group(2)
            ext_id = f"ext:NORMA:{num}/{year}"
            ents.append({"id": ext_id, "type": "NORMA", "props": {"external": True, "short_ref": f"{num}/{year}"}})
            rels.append({
                "type": "CITA",
                "start_id": u["unit_id"],
                "end_id": ext_id,
                "props": {},
            })

        # IMPATTA_SU – link norma → clausola number mentioned (or vice‑versa)
        if IMPATTA_RX.search(text):
            for cm in CLAUSOLA_REF_RX.finditer(text):
                claus_no = cm.group(1)
                # prefer local clause in same doc if contract; otherwise build synthetic target id
                if meta.get("doc_type") == "CONTRATTO":
                    end_id = f"{meta['doc_id']}:CLAUSOLA:{claus_no}"
                else:
                    end_id = f"ext:CLAUSOLA:{claus_no}"
                    ents.append({"id": end_id, "type": "CLAUSOLA", "props": {"external": True}})
                rels.append({
                    "type": "IMPATTA_SU",
                    "start_id": u["unit_id"],
                    "end_id": end_id,
                    "props": {"hypothesis": True},  # heuristically inferred
                })

    # De‑duplicate entities by id
    by_id: Dict[str, Dict[str, Any]] = {}
    for e in ents:
        by_id.setdefault(e["id"], e).update(e)
    ents = list(by_id.values())

    return ents, rels
