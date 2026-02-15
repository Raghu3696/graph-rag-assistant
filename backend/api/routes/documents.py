"""
api/routes/documents.py — Document upload and management endpoints.
"""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from loguru import logger

from config import get_settings
from rag.ingestion import ingest_file

router = APIRouter()
settings = get_settings()

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md", ".markdown", ".docx"}
MAX_BYTES = settings.max_file_size_mb * 1024 * 1024

UseCaseLiteral = Literal["general", "enterprise", "cloud", "incident", "policy", "research"]


class IngestionResult(BaseModel):
    filename:      str
    pages_loaded:  int
    chunks_created: int
    vectors_stored: int
    graph_entities: int
    use_case:      str
    status:        str


@router.post("/upload", response_model=IngestionResult)
async def upload_document(
    file:        UploadFile = File(...),
    use_case:    UseCaseLiteral = Form("general"),
    build_graph: bool = Form(True),
):
    """Upload and index a document (PDF, TXT, Markdown, DOCX)."""
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, detail=f"Unsupported type '{ext}'. Allowed: {ALLOWED_EXTENSIONS}")

    data = await file.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(413, detail=f"File too large. Max: {settings.max_file_size_mb} MB")

    logger.info(f"Upload: {file.filename} ({len(data) / 1024:.1f} KB) use_case={use_case}")

    try:
        return await ingest_file(
            file_bytes=data,
            filename=file.filename or "unknown",
            use_case=use_case,
            build_graph=build_graph,
        )
    except ValueError as exc:
        raise HTTPException(400, detail=str(exc))
    except Exception as exc:
        logger.error(f"Ingestion error: {exc}")
        raise HTTPException(500, detail=f"Ingestion failed: {exc}")


@router.post("/upload-batch")
async def upload_batch(
    files:    list[UploadFile] = File(...),
    use_case: UseCaseLiteral = Form("general"),
):
    """Upload and index multiple documents at once."""
    results, errors = [], []
    for f in files:
        try:
            data = await f.read()
            ext = Path(f.filename or "").suffix.lower()
            if ext not in ALLOWED_EXTENSIONS:
                errors.append({"filename": f.filename, "error": f"Unsupported type: {ext}"})
                continue
            result = await ingest_file(data, f.filename or "unknown", use_case=use_case)
            results.append(result)
        except Exception as exc:
            errors.append({"filename": f.filename, "error": str(exc)})
    return {"processed": len(results), "failed": len(errors), "results": results, "errors": errors}


@router.get("/supported-types")
async def supported_types():
    return {
        "extensions": sorted(ALLOWED_EXTENSIONS),
        "max_file_size_mb": settings.max_file_size_mb,
        "use_cases": ["general", "enterprise", "cloud", "incident", "policy", "research"],
    }
