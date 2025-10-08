from __future__ import annotations
import os

QDRANT_URL = os.getenv("QDRANT_URL", "http://qdrant:6333")
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "chunks")
QDRANT_VECTOR_DIM = int(os.getenv("QDRANT_VECTOR_DIM", "384"))
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://neo4j:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")
HTTP_TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "15"))
SERVICE_NAME = "knowledge"
