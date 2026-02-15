"""
config.py — Application settings loaded from environment / .env file.
"""
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── LLM ──────────────────────────────────────────────────
    llm_provider: Literal["openai", "ollama"] = "openai"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3"

    # ── Embeddings ───────────────────────────────────────────
    embedding_provider: Literal["openai", "huggingface"] = "openai"
    embedding_model: str = "text-embedding-3-small"

    # ── Vector Store ─────────────────────────────────────────
    vector_store: Literal["chroma", "faiss"] = "chroma"
    chroma_host: str = "localhost"
    chroma_port: int = 8001
    faiss_index_path: str = "./data/faiss_index"

    # ── Neo4j ────────────────────────────────────────────────
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_username: str = "neo4j"
    neo4j_password: str = "password"
    neo4j_database: str = "neo4j"

    # ── API ──────────────────────────────────────────────────
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    cors_origins: str = "http://localhost:3000,http://localhost:5173"
    secret_key: str = "change-this-secret"

    # ── Document Processing ──────────────────────────────────
    chunk_size: int = 512
    chunk_overlap: int = 64
    max_file_size_mb: int = 50

    # ── Agent Config ─────────────────────────────────────────
    max_retrieval_docs: int = 10
    max_graph_hops: int = 2
    agent_temperature: float = 0.1
    generator_temperature: float = 0.7

    # ── Logging ──────────────────────────────────────────────
    log_level: str = "INFO"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",")]


@lru_cache
def get_settings() -> Settings:
    return Settings()
