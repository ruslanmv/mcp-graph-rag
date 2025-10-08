from __future__ import annotations
from pydantic import BaseModel, Field
from typing import List, Optional, Dict


class Locator(BaseModel):
    page: Optional[int] = Field(default=None, description="Page number if available")
    anchor: Optional[str] = Field(default=None, description="Document anchor id like art12.c3")
    url: Optional[str] = Field(default=None, description="Presigned or public URL to jump to the source")


class Chunk(BaseModel):
    chunk_id: str
    source_id: str
    article: Optional[str] = None
    clause: Optional[str] = None
    text: str
    score: Optional[float] = None
    locators: List[Locator] = Field(default_factory=list)


class Node(BaseModel):
    node_id: str
    type: str
    title: Optional[str] = None
    date_effective: Optional[str] = None  # ISO date


class Edge(BaseModel):
    src: str
    rel: str  # CITA, MODIFICA, ABROGA, IMPATTA_SU, VERSION_OF, etc.
    dst: str
    valid_from: Optional[str] = None
    valid_to: Optional[str] = None


class ContextBundle(BaseModel):
    chunks: List[Chunk]
    anchors: List[Locator] = Field(default_factory=list)
    nodes: List[Node] = Field(default_factory=list)
    edges: List[Edge] = Field(default_factory=list)
    lineage: Dict[str, str] = Field(default_factory=dict)
    as_of_date: Optional[str] = None


class AnswerPackage(BaseModel):
    answer_html: str
    citations: List[Locator] = Field(default_factory=list)
    artifacts: List[str] = Field(default_factory=list)  # HTML/PDF ids if any
    prompt_hash: Optional[str] = None
    model_version: Optional[str] = None
    anchors: List[Locator] = Field(default_factory=list)
