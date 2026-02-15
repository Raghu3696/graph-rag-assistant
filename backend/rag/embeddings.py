"""
rag/embeddings.py — Embedding model abstraction (OpenAI / HuggingFace).
"""
from functools import lru_cache

from langchain_openai import OpenAIEmbeddings
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.embeddings import Embeddings

from config import get_settings

settings = get_settings()


@lru_cache(maxsize=1)
def get_embeddings() -> Embeddings:
    """Return configured embedding model (singleton)."""
    if settings.embedding_provider == "openai":
        return OpenAIEmbeddings(
            model=settings.embedding_model,
            api_key=settings.openai_api_key,
        )
    elif settings.embedding_provider == "huggingface":
        return HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
    raise ValueError(f"Unknown embedding provider: {settings.embedding_provider}")
