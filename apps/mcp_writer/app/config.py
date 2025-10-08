from __future__ import annotations
import os
from fastapi import FastAPI
from apps.mcp_writer.app.service.draft import router as draft_router
from apps.mcp_writer.app.service.redline import router as redline_router
from apps.mcp_writer.app.service.render import router as render_router
from libs.util.logging import setup_json_logging, instrument_fastapi

S3_ENDPOINT = os.getenv("S3_ENDPOINT", "http://minio:9000")
S3_BUCKET = os.getenv("S3_BUCKET", "docs")

setup_json_logging()
app = FastAPI(title="Writer MCP", version="0.2.0")
instrument_fastapi(app)

app.include_router(draft_router, prefix="")
app.include_router(redline_router, prefix="")
app.include_router(render_router, prefix="")

@app.get("/health")
def health():
    return {"ok": True}
