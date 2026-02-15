"""
rag/vector_store.py — Vector database wrapper (ChromaDB / FAISS).
"""
from __future__ import annotations

import os
from functools import lru_cache
from typing import List

from langchain_core.documents import Document
from loguru import logger

from config import get_settings
from rag.embeddings import get_embeddings

settings = get_settings()


@lru_cache(maxsize=1)
def get_vector_store():
    """Return configured vector store instance (singleton)."""
    embeddings = get_embeddings()

    if settings.vector_store == "chroma":
        import chromadb
        from langchain_community.vectorstores import Chroma

        client = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
        store = Chroma(
            client=client,
            collection_name="rag_documents",
            embedding_function=embeddings,
        )
        logger.info(f"ChromaDB connected at {settings.chroma_host}:{settings.chroma_port}")
        return store

    elif settings.vector_store == "faiss":
        from langchain_community.vectorstores import FAISS

        index_path = settings.faiss_index_path
        if os.path.exists(index_path):
            store = FAISS.load_local(index_path, embeddings, allow_dangerous_deserialization=True)
            logger.info(f"FAISS index loaded from {index_path}")
        else:
            os.makedirs(os.path.dirname(index_path) or ".", exist_ok=True)
            store = FAISS.from_texts(["__init__"], embeddings)
            store.save_local(index_path)
            logger.info(f"FAISS new index created at {index_path}")
        return store

    raise ValueError(f"Unknown vector store: {settings.vector_store}")


def _save_faiss():
    if settings.vector_store == "faiss":
        get_vector_store().save_local(settings.faiss_index_path)


async def add_documents(documents: List[Document]) -> List[str]:
    """Embed and store documents; return their IDs."""
    store = get_vector_store()
    ids = store.add_documents(documents)
    _save_faiss()
    logger.info(f"Stored {len(documents)} chunks in vector store")
    return ids


async def similarity_search_with_score(
    query: str,
    k: int = 5,
) -> List[tuple[Document, float]]:
    """Return top-k (Document, score) pairs for a query."""
    return get_vector_store().similarity_search_with_relevance_scores(query, k=k)
