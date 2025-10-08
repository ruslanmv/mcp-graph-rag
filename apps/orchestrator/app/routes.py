from __future__ import annotations
from fastapi import FastAPI
from .run import chat

app = FastAPI(title="Orchestrator Routes")
app.add_api_route("/chat", chat, methods=["POST"])  # simple proxy to keep import path stable
