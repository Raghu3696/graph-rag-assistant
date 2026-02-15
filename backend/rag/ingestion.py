"""
rag/ingestion.py — Document loading, chunking, and ingestion pipeline.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import List

from langchain_core.documents import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
from loguru import logger

from config import get_settings
from rag.vector_store import add_documents
from knowledge_graph.graph_builder import build_knowledge_graph

settings = get_settings()


def _content_hash(text: str) -> str:
    return hashlib.md5(text.encode()).hexdigest()[:12]


# ── File loaders ──────────────────────────────────────────────

def _load_pdf(data: bytes, filename: str) -> List[Document]:
    import pypdf
    import io
    reader = pypdf.PdfReader(io.BytesIO(data))
    docs = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        if text.strip():
            docs.append(Document(
                page_content=text,
                metadata={"source": filename, "page": i + 1, "file_type": "pdf"},
            ))
    return docs


def _load_text(data: bytes, filename: str) -> List[Document]:
    return [Document(
        page_content=data.decode("utf-8", errors="replace"),
        metadata={"source": filename, "file_type": "text"},
    )]


def _load_markdown(data: bytes, filename: str) -> List[Document]:
    import re
    import markdown as md
    text = data.decode("utf-8", errors="replace")
    html = md.markdown(text)
    plain = re.sub(r"<[^>]+>", "", html)
    return [Document(
        page_content=plain,
        metadata={"source": filename, "file_type": "markdown"},
    )]


def _load_docx(data: bytes, filename: str) -> List[Document]:
    import docx
    import io
    doc = docx.Document(io.BytesIO(data))
    text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    return [Document(
        page_content=text,
        metadata={"source": filename, "file_type": "docx"},
    )]


_LOADERS = {
    ".pdf": _load_pdf,
    ".txt": _load_text,
    ".md": _load_markdown,
    ".markdown": _load_markdown,
    ".docx": _load_docx,
}


def load_file(data: bytes, filename: str) -> List[Document]:
    """Dispatch to the correct loader by file extension."""
    ext = Path(filename).suffix.lower()
    loader = _LOADERS.get(ext)
    if not loader:
        raise ValueError(f"Unsupported file type '{ext}'. Supported: {list(_LOADERS)}")
    return loader(data, filename)


def chunk_documents(documents: List[Document], use_case: str = "general") -> List[Document]:
    """Split documents into overlapping chunks and enrich metadata."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(documents)
    for i, chunk in enumerate(chunks):
        chunk.metadata.update({
            "chunk_id": f"{_content_hash(chunk.page_content)}_{i}",
            "use_case": use_case,
            "chunk_index": i,
            "total_chunks": len(chunks),
        })
    logger.debug(f"Chunked {len(documents)} docs → {len(chunks)} chunks")
    return chunks


# ── Main ingestion entry point ────────────────────────────────

async def ingest_file(
    file_bytes: bytes,
    filename: str,
    use_case: str = "general",
    build_graph: bool = True,
) -> dict:
    """
    Full pipeline:
      1. Load file → Documents
      2. Chunk into overlapping segments
      3. Embed + store in vector DB
      4. Optionally build knowledge graph
    """
    logger.info(f"Ingesting '{filename}' | use_case={use_case}")

    raw_docs = load_file(file_bytes, filename)
    logger.info(f"  Loaded {len(raw_docs)} sections")

    chunks = chunk_documents(raw_docs, use_case=use_case)
    logger.info(f"  Created {len(chunks)} chunks")

    ids = await add_documents(chunks)
    logger.info(f"  Stored {len(ids)} vectors")

    graph_entities = 0
    if build_graph:
        try:
            result = await build_knowledge_graph(raw_docs, source=filename, use_case=use_case)
            graph_entities = result.get("entities_created", 0)
            logger.info(f"  Graph: {graph_entities} entities")
        except Exception as exc:
            logger.warning(f"  Graph build failed (non-fatal): {exc}")

    return {
        "filename": filename,
        "pages_loaded": len(raw_docs),
        "chunks_created": len(chunks),
        "vectors_stored": len(ids),
        "graph_entities": graph_entities,
        "use_case": use_case,
        "status": "success",
    }
