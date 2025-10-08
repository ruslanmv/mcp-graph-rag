from __future__ import annotations
import logging
import math
import os
from typing import Any, Dict, List, Optional

import requests

logger = logging.getLogger(__name__)

QDRANT_URL = os.getenv("QDRANT_URL", "http://qdrant:6333")
COLLECTION = os.getenv("QDRANT_COLLECTION", "mcp_chunks")
VECTOR_DIM = int(os.getenv("QDRANT_VECTOR_DIM", "384"))
TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "15"))


class _LazyEmbedder:
    """Pluggable embedder: uses sentence-transformers when available, fallback to hashed BoW."""

    def __init__(self, dim: int):
        self.dim = dim
        self._model = None
        self._tokenizer = None

    def _ensure_model(self) -> None:
        if self._model is not None:
            return
        model_name = os.getenv("EMBED_MODEL")
        if not model_name:
            return
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore
            self._model = SentenceTransformer(model_name)
        except Exception as e:  # pragma: no cover
            logger.warning("Falling back to hashing embedder: %s", e)
            self._model = None

    def embed(self, text: str) -> List[float]:
        if not text:
            return [0.0] * self.dim
        self._ensure_model()
        if self._model is not None:
            vec = self._model.encode(text, normalize_embeddings=True)
            return list(map(float, vec))
        # fallback hashing
        vec = [0.0] * self.dim
        for tok in text.lower().split():
            h = hash(tok) % self.dim
            vec[h] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


class VectorClient:
    def __init__(self, url: Optional[str] = None, collection: Optional[str] = None, dim: Optional[int] = None, distance: str = "Cosine"):
        self.url = url or QDRANT_URL
        self.collection = collection or COLLECTION
        self.dim = int(dim or VECTOR_DIM)
        self.distance = distance
        self.embedder = _LazyEmbedder(self.dim)

    def ensure_collection(self) -> None:
        r = requests.get(f"{self.url}/collections/{self.collection}", timeout=TIMEOUT)
        if r.status_code == 200:
            return
        body = {
            "vectors": {"size": self.dim, "distance": self.distance},
            "optimizers_config": {"default_segment_number": 2},
        }
        cr = requests.put(f"{self.url}/collections/{self.collection}", json=body, timeout=TIMEOUT)
        cr.raise_for_status()
        logger.info("Created Qdrant collection %s", self.collection)

    def upsert(self, points: List[Dict[str, Any]]) -> None:
        if not points:
            return
        self.ensure_collection()
        qpoints = []
        for p in points:
            text = p.get("text", "")
            vec = self.embedder.embed(text)
            qpoints.append({"id": p.get("id"), "vector": vec, "payload": p.get("payload", {})})
        body = {"points": qpoints}
        r = requests.put(f"{self.url}/collections/{self.collection}/points?wait=true", json=body, timeout=TIMEOUT)
        r.raise_for_status()

    def search(self, query: str, k: int = 10, filters: Dict[str, Any] | None = None) -> List[Dict[str, Any]]:
        self.ensure_collection()
        vec = self.embedder.embed(query)
        body: Dict[str, Any] = {
            "vector": vec,
            "limit": int(k),
            "with_payload": True,
        }
        if filters:
            body["filter"] = {"must": [{"key": k, "match": {"value": v}} for k, v in filters.items()]}
        res = requests.post(f"{self.url}/collections/{self.collection}/points/search", json=body, timeout=TIMEOUT)
        res.raise_for_status()
        hits = res.json().get("result", [])
        out = []
        for h in hits:
            pl = h.get("payload", {})
            pl["score"] = h.get("score", 0.0)
            out.append(pl)
        return out
