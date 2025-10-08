from __future__ import annotations
from fastapi import FastAPI

from .routers import router as writer_router

app = FastAPI(title="Writer MCP", version="0.2.0")
app.include_router(writer_router)
