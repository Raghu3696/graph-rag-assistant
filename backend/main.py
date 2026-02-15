"""
main.py — FastAPI application entry point.
"""
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from config import get_settings
from api.routes import documents, graph, query

settings = get_settings()

# ── Logger setup ──────────────────────────────────────────────
logger.remove()
logger.add(
    sys.stdout,
    level=settings.log_level,
    colorize=True,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | {message}",
)


# ── Lifespan (startup / shutdown) ─────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 RAG Knowledge Graph Assistant starting up...")

    # Verify Neo4j — fail gracefully if unavailable
    try:
        from knowledge_graph.neo4j_client import Neo4jClient
        await Neo4jClient().verify_connection()
        logger.info("✅ Neo4j connected")
    except Exception as exc:
        logger.warning(f"⚠  Neo4j unavailable ({exc}) — graph features disabled")

    # Verify vector store — fail gracefully if unavailable
    try:
        from rag.vector_store import get_vector_store
        get_vector_store()
        logger.info("✅ Vector store ready")
    except Exception as exc:
        logger.warning(f"⚠  Vector store unavailable ({exc})")

    yield

    logger.info("🛑 Shutting down")


# ── Application ───────────────────────────────────────────────
app = FastAPI(
    title="RAG Knowledge Graph Assistant",
    description=(
        "Multi-agent AI system combining RAG + Knowledge Graphs "
        "for intelligent document analysis and Q&A."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────
app.include_router(query.router,     prefix="/api/query",     tags=["Query"])
app.include_router(documents.router, prefix="/api/documents", tags=["Documents"])
app.include_router(graph.router,     prefix="/api/graph",     tags=["Knowledge Graph"])


@app.get("/", tags=["Health"])
async def root():
    return {"name": "RAG Knowledge Graph Assistant", "version": "1.0.0", "docs": "/docs"}


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=settings.backend_host, port=settings.backend_port, reload=True)
