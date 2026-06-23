"""Pydantic request/response models for the recipe service.

These are the typed-boundary contracts. They must mirror the TypeScript
interfaces in `web/lib/types.ts` exactly — drift produces silent render
failures in the Next.js frontend.
"""
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


# --- /extract --------------------------------------------------------

class ExtractRequest(BaseModel):
    """Request body for POST /extract."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(..., min_length=1, max_length=5000)


class Entity(BaseModel):
    """A single named-entity span."""

    model_config = ConfigDict(extra="forbid")

    text: str
    label: str
    start: int
    end: int


class ExtractResponse(BaseModel):
    """Response body for POST /extract."""

    model_config = ConfigDict(extra="forbid")

    entities: list[Entity]


# --- /kg/query -------------------------------------------------------

class KGRequest(BaseModel):
    """Request body for POST /kg/query."""

    model_config = ConfigDict(extra="forbid")

    question: str = Field(..., min_length=1, max_length=500)


class KGResponse(BaseModel):
    """Response body for POST /kg/query."""

    model_config = ConfigDict(extra="forbid")

    cypher: str
    rows: list[dict[str, Any]]
    count: int


class UnsupportedQueryDetail(BaseModel):
    """Structured detail returned on 422 from /kg/query."""

    model_config = ConfigDict(extra="forbid")

    reason: Literal["unsupported_question"]
    supported_patterns: list[str]


# --- /rag/answer -----------------------------------------------------

class RAGRequest(BaseModel):
    """Request body for POST /rag/answer."""

    model_config = ConfigDict(extra="forbid")

    question: str = Field(..., min_length=1, max_length=500)
    k: int = Field(default=4, ge=1, le=10)


class Citation(BaseModel):
    """One citation: chunk id and retrieval score."""

    model_config = ConfigDict(extra="forbid")

    chunk_id: int
    score: float


class RAGResponse(BaseModel):
    """Response body for POST /rag/answer."""

    model_config = ConfigDict(extra="forbid")

    answer: str
    citations: list[Citation]
    confidence: float


# --- Health / readiness ---------------------------------------------

class HealthResponse(BaseModel):
    """Liveness response."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"]


class ReadyDetail(BaseModel):
    """Readiness detail naming each backend's status."""

    model_config = ConfigDict(extra="forbid")

    neo4j: str
    weaviate: str
