"""
rag/retriever.py — Hybrid retriever: vector search + knowledge graph.
"""
from __future__ import annotations

import asyncio
from typing import List

from langchain_core.documents import Document
from loguru import logger

from rag.vector_store import similarity_search_with_score
from knowledge_graph.neo4j_client import Neo4jClient


async def vector_retrieve(query: str, k: int = 5) -> List[Document]:
    """Top-k vector similarity search."""
    results = await similarity_search_with_score(query, k=k)
    docs = []
    for doc, score in results:
        doc.metadata["relevance_score"] = round(score, 4)
        docs.append(doc)
    logger.debug(f"Vector search → {len(docs)} docs")
    return docs


async def graph_retrieve(query: str, k: int = 5) -> List[Document]:
    """Retrieve relevant entities from the Neo4j knowledge graph."""
    try:
        results = await Neo4jClient().search_entities(query, limit=k)
        docs = []
        for record in results:
            content = (
                f"Entity: {record.get('name', '')}\n"
                f"Type: {record.get('type', '')}\n"
                f"Description: {record.get('description', '')}\n"
                f"Related to: {', '.join(record.get('relations', []))}"
            )
            docs.append(Document(
                page_content=content,
                metadata={
                    "source": "knowledge_graph",
                    "entity_id": record.get("id", ""),
                    "entity_type": record.get("type", ""),
                },
            ))
        logger.debug(f"Graph search → {len(docs)} entities")
        return docs
    except Exception as exc:
        logger.warning(f"Graph retrieval skipped: {exc}")
        return []


async def hybrid_retrieve(
    query: str,
    k: int = 5,
    use_case: str | None = None,
    use_graph: bool = True,
    alpha: float = 0.7,
) -> List[Document]:
    """
    Hybrid retrieval combining vector and graph results.
    alpha controls the vector/graph ratio (1.0 = pure vector).
    """
    vector_k = max(1, int(k * alpha))
    graph_k = max(1, k - vector_k)

    async def _empty() -> List[Document]:
        return []

    vector_docs, graph_docs = await asyncio.gather(
        vector_retrieve(query, k=vector_k),
        graph_retrieve(query, k=graph_k) if use_graph else _empty(),
    )

    # Deduplicate by content fingerprint
    seen: set[int] = set()
    combined: List[Document] = []
    for doc in vector_docs + graph_docs:
        key = hash(doc.page_content[:100])
        if key not in seen:
            seen.add(key)
            combined.append(doc)

    logger.info(f"Hybrid retrieve → {len(combined)} docs (vector={len(vector_docs)}, graph={len(graph_docs)})")
    return combined[:k]
