"""Pydantic data models for MCP Graph-RAG.

This module defines all Pydantic models used across the MCP Graph-RAG system,
providing type-safe data structures with validation for API contracts, data
exchange between services, and internal data representations.

The schemas follow a hierarchical structure:
    - Locator: Document reference information
    - Chunk: Text chunk with metadata and locators
    - Node: Knowledge graph node
    - Edge: Knowledge graph relationship
    - ContextBundle: Complete context for answer generation
    - AnswerPackage: Generated answer with citations and artifacts

Author: Ruslan Magana (https://ruslanmv.com)
License: Apache 2.0
"""

from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class Locator(BaseModel):
    """Document locator for citation and source reference.

    Attributes:
        page: Optional page number in the source document
        anchor: Optional anchor ID (e.g., "art12.c3" for article 12, comma 3)
        url: Optional presigned or public URL to the source location
    """

    page: Optional[int] = Field(
        default=None,
        description="Page number if available in the source document",
        ge=1,
    )
    anchor: Optional[str] = Field(
        default=None,
        description="Document anchor identifier (e.g., art12.c3)",
        min_length=1,
        max_length=100,
    )
    url: Optional[str] = Field(
        default=None,
        description="Presigned or public URL to jump to the source",
        max_length=2048,
    )

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: Optional[str]) -> Optional[str]:
        """Validate URL format if provided.

        Args:
            v: URL string to validate

        Returns:
            Validated URL string

        Raises:
            ValueError: If URL format is invalid
        """
        if v is not None and not (
            v.startswith("http://") or v.startswith("https://") or v.startswith("s3://")
        ):
            raise ValueError("URL must start with http://, https://, or s3://")
        return v


class Chunk(BaseModel):
    """Text chunk with metadata and source information.

    Represents a semantic chunk of text from a document, enriched with
    metadata and locator information for citation purposes.

    Attributes:
        chunk_id: Unique identifier for the chunk
        source_id: Identifier of the source document
        article: Optional article number from regulatory documents
        clause: Optional clause identifier from contracts
        text: The actual text content of the chunk
        score: Optional relevance score from retrieval
        locators: List of locators for source referencing
    """

    chunk_id: str = Field(
        ..., description="Unique identifier for the chunk", min_length=1, max_length=100
    )
    source_id: str = Field(
        ...,
        description="Identifier of the source document",
        min_length=1,
        max_length=100,
    )
    article: Optional[str] = Field(
        default=None,
        description="Article number from regulatory documents",
        max_length=50,
    )
    clause: Optional[str] = Field(
        default=None, description="Clause identifier from contracts", max_length=50
    )
    text: str = Field(
        ...,
        description="The actual text content of the chunk",
        min_length=1,
        max_length=10000,
    )
    score: Optional[float] = Field(
        default=None,
        description="Relevance score from retrieval (0.0 to 1.0)",
        ge=0.0,
        le=1.0,
    )
    locators: List[Locator] = Field(
        default_factory=list, description="List of locators for source referencing"
    )


class Node(BaseModel):
    """Knowledge graph node representation.

    Represents a node in the knowledge graph with type, identifier,
    and temporal validity information.

    Attributes:
        node_id: Unique node identifier
        type: Node type (NORMA, ARTICOLO, COMMA, CONTRATTO, CLAUSOLA)
        title: Optional human-readable title
        date_effective: Optional effective date (ISO 8601 format)
    """

    node_id: str = Field(
        ..., description="Unique node identifier", min_length=1, max_length=100
    )
    type: str = Field(
        ...,
        description="Node type (NORMA, ARTICOLO, COMMA, CONTRATTO, CLAUSOLA)",
        min_length=1,
        max_length=50,
    )
    title: Optional[str] = Field(
        default=None, description="Human-readable title or name", max_length=500
    )
    date_effective: Optional[str] = Field(
        default=None,
        description="Effective date in ISO 8601 format (YYYY-MM-DD)",
        pattern=r"^\d{4}-\d{2}-\d{2}$",
    )


class Edge(BaseModel):
    """Knowledge graph relationship (edge) representation.

    Represents a directed relationship between two nodes with
    temporal validity information.

    Attributes:
        src: Source node identifier
        rel: Relationship type (CITA, MODIFICA, ABROGA, IMPATTA_SU, VERSION_OF, CONTAINS)
        dst: Destination node identifier
        valid_from: Optional start date of validity (ISO 8601)
        valid_to: Optional end date of validity (ISO 8601)
    """

    src: str = Field(
        ..., description="Source node identifier", min_length=1, max_length=100
    )
    rel: str = Field(
        ...,
        description="Relationship type (CITA, MODIFICA, ABROGA, IMPATTA_SU, VERSION_OF, CONTAINS)",
        min_length=1,
        max_length=50,
    )
    dst: str = Field(
        ..., description="Destination node identifier", min_length=1, max_length=100
    )
    valid_from: Optional[str] = Field(
        default=None,
        description="Start date of validity in ISO 8601 format (YYYY-MM-DD)",
        pattern=r"^\d{4}-\d{2}-\d{2}$",
    )
    valid_to: Optional[str] = Field(
        default=None,
        description="End date of validity in ISO 8601 format (YYYY-MM-DD)",
        pattern=r"^\d{4}-\d{2}-\d{2}$",
    )


class ContextBundle(BaseModel):
    """Complete context bundle for answer generation.

    Encapsulates all information needed for generating an answer:
    retrieved chunks, graph structure, lineage information, and
    temporal context.

    Attributes:
        chunks: List of retrieved text chunks
        anchors: List of source locators
        nodes: List of graph nodes relevant to the query
        edges: List of graph edges (relationships)
        lineage: Mapping of entity IDs to their applicable versions
        as_of_date: Optional temporal context date (ISO 8601)
    """

    chunks: List[Chunk] = Field(..., description="List of retrieved text chunks")
    anchors: List[Locator] = Field(
        default_factory=list, description="List of source locators for citations"
    )
    nodes: List[Node] = Field(
        default_factory=list, description="List of graph nodes relevant to the query"
    )
    edges: List[Edge] = Field(
        default_factory=list, description="List of graph edges (relationships)"
    )
    lineage: Dict[str, str] = Field(
        default_factory=dict,
        description="Mapping of entity IDs to their applicable versions",
    )
    as_of_date: Optional[str] = Field(
        default=None,
        description="Temporal context date in ISO 8601 format (YYYY-MM-DD)",
        pattern=r"^\d{4}-\d{2}-\d{2}$",
    )


class AnswerPackage(BaseModel):
    """Generated answer package with citations and artifacts.

    Contains the generated answer along with all supporting information:
    citations, artifacts (redlines, PDFs), provenance metadata, and
    source anchors.

    Attributes:
        answer_html: Generated answer in HTML format
        citations: List of citation locators
        artifacts: List of artifact identifiers (S3 URLs, file IDs)
        prompt_hash: Optional hash of the prompt for caching/deduplication
        model_version: Optional LLM model version used for generation
        anchors: List of source anchors referenced in the answer
    """

    answer_html: str = Field(
        ..., description="Generated answer in HTML format", min_length=1
    )
    citations: List[Locator] = Field(
        default_factory=list, description="List of citation locators"
    )
    artifacts: List[str] = Field(
        default_factory=list,
        description="List of artifact identifiers (HTML/PDF URLs or IDs)",
    )
    prompt_hash: Optional[str] = Field(
        default=None,
        description="Hash of the prompt for caching/deduplication",
        max_length=64,
    )
    model_version: Optional[str] = Field(
        default=None,
        description="LLM model version used for generation",
        max_length=100,
    )
    anchors: List[Locator] = Field(
        default_factory=list,
        description="List of source anchors referenced in the answer",
    )


__all__ = [
    "Locator",
    "Chunk",
    "Node",
    "Edge",
    "ContextBundle",
    "AnswerPackage",
]
