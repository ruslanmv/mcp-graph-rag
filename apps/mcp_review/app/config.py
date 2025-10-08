from __future__ import annotations
import os
from fastapi import FastAPI
from apps.mcp_review.app.service.validate import router as validate_router
from apps.mcp_review.app.service.hitl import router as hitl_router
from libs.util.logging import setup_json_logging, instrument_fastapi

DB_URL = os.getenv("DATABASE_URL", "sqlite:///data/review.db")

setup_json_logging()
app = FastAPI(title="Review MCP", version="0.2.0")
instrument_fastapi(app)

app.include_router(validate_router, prefix="")
app.include_router(hitl_router, prefix="")

@app.get("/health")
def health():
    return {"ok": True}
