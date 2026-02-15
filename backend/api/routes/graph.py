"""
api/routes/graph.py — Knowledge graph query and visualisation endpoints.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from loguru import logger

from knowledge_graph.neo4j_client import Neo4jClient

router = APIRouter()


@router.get("/data")
async def get_graph_data(
    use_case: str | None = Query(None),
    limit: int = Query(100, ge=10, le=500),
):
    """Return nodes + edges for the frontend graph visualiser."""
    try:
        return await Neo4jClient().get_graph_data(use_case=use_case, limit=limit)
    except Exception as exc:
        logger.error(f"Graph data error: {exc}")
        raise HTTPException(503, detail=f"Graph unavailable: {exc}")


@router.get("/entities")
async def search_entities(
    query: str = Query(..., min_length=1),
    limit: int = Query(10, ge=1, le=50),
):
    """Search entities by name or description."""
    try:
        results = await Neo4jClient().search_entities(query, limit=limit)
        return {"entities": results, "count": len(results)}
    except Exception as exc:
        raise HTTPException(503, detail=str(exc))


@router.get("/entities/{entity_name}/neighbors")
async def get_neighbors(
    entity_name: str,
    hops: int = Query(2, ge=1, le=3),
):
    """Return all entities connected to a specific entity within N hops."""
    try:
        neighbors = await Neo4jClient().get_entity_neighbors(entity_name, hops=hops)
        return {"entity": entity_name, "hops": hops, "neighbors": neighbors, "count": len(neighbors)}
    except Exception as exc:
        raise HTTPException(503, detail=str(exc))


@router.get("/stats")
async def get_stats():
    """Return graph statistics (graceful if Neo4j unavailable)."""
    try:
        return await Neo4jClient().get_stats()
    except Exception as exc:
        logger.warning(f"Graph stats unavailable: {exc}")
        return {"entities": 0, "relationships": 0, "status": "unavailable"}
