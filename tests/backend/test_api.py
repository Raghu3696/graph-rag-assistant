"""
tests/backend/test_api.py — API integration tests
"""
import os
import sys

import pytest
from httpx import AsyncClient, ASGITransport

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../backend"))


@pytest.fixture
async def client():
    from main import app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def test_health(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


async def test_root(client):
    r = await client.get("/")
    assert r.status_code == 200
    data = r.json()
    assert "name" in data
    assert "version" in data


async def test_supported_types(client):
    r = await client.get("/api/documents/supported-types")
    assert r.status_code == 200
    data = r.json()
    assert ".pdf" in data["extensions"]
    assert ".txt" in data["extensions"]
    assert ".md" in data["extensions"]
    assert ".docx" in data["extensions"]


async def test_upload_invalid_type(client):
    r = await client.post(
        "/api/documents/upload",
        files={"file": ("test.csv", b"col1,col2\n1,2", "text/csv")},
        data={"use_case": "general", "build_graph": "false"},
    )
    assert r.status_code == 400
    assert "Unsupported" in r.json()["detail"]


async def test_graph_stats_graceful(client):
    """Graph stats endpoint should return 200 even if Neo4j is down."""
    r = await client.get("/api/graph/stats")
    assert r.status_code == 200
    data = r.json()
    assert "entities" in data
    assert "relationships" in data
