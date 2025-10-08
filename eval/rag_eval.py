from __future__ import annotations
import json
import os
from typing import Dict, List

import requests

DEFAULT_KNOWLEDGE_URL = os.getenv("KNOWLEDGE_URL", "http://localhost:8001")


# Metrics

def precision_at_k(retrieved: List[str], relevant: List[str], k: int = 5) -> float:
    return len([c for c in retrieved[:k] if c in relevant]) / max(1, k)


def eval_retrieval(gold: List[Dict], results: List[Dict]):
    gold_map = {g["q"]: set(g["relevant_chunk_ids"]) for g in gold}
    rows = []
    for r in results:
        q = r["q"]
        rel = gold_map.get(q, set())
        rows.append({"q": q, "p@5": precision_at_k(r["retrieved"], list(rel), k=5)})
    return rows


def eval_answer_faithfulness(answer: str, sources: List[str]) -> float:
    # naive lexical containment as a placeholder for L1
    if not answer or not sources:
        return 0.0
    tokens = set(answer.lower().split())
    stoks = set(" ".join(sources).lower().split())
    return len(tokens & stoks) / max(1, len(tokens))


# Runner

def run_retrieval_eval(gold_path: str = "eval/gold/qa.jsonl", knowledge_url: str = DEFAULT_KNOWLEDGE_URL) -> List[Dict]:
    gold: List[Dict] = []
    with open(gold_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            gold.append(json.loads(line))

    results: List[Dict] = []
    for g in gold:
        q = g["q"]
        resp = requests.post(f"{knowledge_url}/search_hybrid", json={"query": q, "k": 8}, timeout=20)
        resp.raise_for_status()
        body = resp.json()
        chunk_ids = [c.get("chunk_id") or c.get("source_id") for c in body.get("chunks", [])]
        results.append({"q": q, "retrieved": chunk_ids})

    rows = eval_retrieval(gold, results)
    return rows


if __name__ == "__main__":
    rows = run_retrieval_eval()
    print(json.dumps(rows, ensure_ascii=False, indent=2))
