from __future__ import annotations
import os

KNOWLEDGE_URL = os.getenv("KNOWLEDGE_URL", "http://knowledge:8000")
WRITER_URL = os.getenv("WRITER_URL", "http://writer:8000")
REVIEW_URL = os.getenv("REVIEW_URL", "http://review:8000")
HTTP_TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "15"))
