"""
agents/retriever_agent.py — Retriever agent node.
"""
from __future__ import annotations

from loguru import logger

from rag.retriever import hybrid_retrieve


async def retriever_node(state: dict) -> dict:
    """
    Perform hybrid retrieval (vector + graph) and populate retrieved_docs.
    """
    query    = state["query"]
    use_case = state.get("use_case", "general")
    top_k    = state.get("top_k", 5)
    use_graph = state.get("use_graph", True)

    logger.info(f"[Retriever] query='{query[:80]}'")

    docs = await hybrid_retrieve(
        query=query,
        k=top_k,
        use_case=use_case if use_case != "general" else None,
        use_graph=use_graph,
    )

    retrieved = [
        {
            "content":         doc.page_content,
            "source":          doc.metadata.get("source", "unknown"),
            "page":            doc.metadata.get("page"),
            "relevance_score": doc.metadata.get("relevance_score", 0.0),
            "source_type":     "graph" if doc.metadata.get("source") == "knowledge_graph" else "document",
        }
        for doc in docs
    ]

    logger.info(f"[Retriever] → {len(retrieved)} docs")
    return {**state, "retrieved_docs": retrieved}
