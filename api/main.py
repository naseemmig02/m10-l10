"""FastAPI application — recipe service."""
from contextlib import asynccontextmanager

import spacy
import weaviate
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from neo4j import GraphDatabase
from sentence_transformers import SentenceTransformer

from .deps import get_embedder, get_generator, get_nlp, get_session, get_weaviate
from .kg import UnsupportedQueryError, wrap_kg_query
from .m8_rag.generator import load_generator
from .models import (
    ExtractRequest,
    ExtractResponse,
    HealthResponse,
    KGRequest,
    KGResponse,
    RAGRequest,
    RAGResponse,
    ReadyDetail,
    UnsupportedQueryDetail,
)
from .nlp import extract_entities
from .rag import compose_rag
from .settings import Settings
from .w9b_mapper.shapes import SUPPORTED_PATTERNS


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Process-scoped resource setup and teardown."""
    settings = Settings()
    app.state.settings = settings
    app.state.neo4j_driver = GraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_user, settings.neo4j_password),
    )
    app.state.weaviate_client = weaviate.Client(settings.weaviate_url)
    app.state.nlp = spacy.load("en_core_web_sm")
    app.state.generator = load_generator()
    app.state.embedder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    try:
        yield
    finally:
        app.state.neo4j_driver.close()


app = FastAPI(title="M10 Recipe Service", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[Settings().web_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/extract", response_model=ExtractResponse)
def extract(req: ExtractRequest, nlp=Depends(get_nlp)):
    """Run spaCy NER on the input text."""
    return ExtractResponse(entities=extract_entities(req.text, nlp))


@app.post("/kg/query", response_model=KGResponse)
def kg_query(req: KGRequest, session=Depends(get_session)):
    """Run the W9B mapper and execute the resulting Cypher."""
    try:
        cypher, params = wrap_kg_query(req.question)
    except UnsupportedQueryError as exc:
        detail = UnsupportedQueryDetail(
            reason="unsupported_question",
            supported_patterns=list(SUPPORTED_PATTERNS),
        )
        raise HTTPException(status_code=422, detail=detail.model_dump()) from exc

    rows = [record.data() for record in session.run(cypher, **params)]
    return KGResponse(cypher=cypher, rows=rows, count=len(rows))


@app.post("/rag/answer", response_model=RAGResponse)
def rag_answer(
    req: RAGRequest,
    weaviate_client=Depends(get_weaviate),
    generator=Depends(get_generator),
    embedder=Depends(get_embedder),
):
    """Retrieve, assemble, generate, cite, and enforce grounding."""
    return RAGResponse.model_validate(
        compose_rag(req.question, embedder, weaviate_client, generator, req.k)
    )


@app.get("/healthz", response_model=HealthResponse)
def healthz():
    """Liveness probe. Must NOT touch Neo4j or Weaviate."""
    return HealthResponse(status="ok")


@app.get("/readyz", response_model=ReadyDetail)
def readyz(session=Depends(get_session), weaviate_client=Depends(get_weaviate)):
    """Readiness probe."""
    detail = ReadyDetail(neo4j="ok", weaviate="ok")

    try:
        session.run("RETURN 1 AS ok").single()
    except Exception:
        detail.neo4j = "error"

    try:
        if not weaviate_client.is_ready():
            detail.weaviate = "error"
    except Exception:
        detail.weaviate = "error"

    if detail.neo4j != "ok" or detail.weaviate != "ok":
        raise HTTPException(status_code=503, detail=detail.model_dump())

    return detail
