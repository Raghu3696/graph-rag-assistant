"""
knowledge_graph/neo4j_client.py — Async Neo4j driver wrapper.
"""
from __future__ import annotations

from typing import Any, Dict, List

from loguru import logger
from neo4j import AsyncGraphDatabase, AsyncDriver

from config import get_settings

settings = get_settings()

_driver: AsyncDriver | None = None


def _get_driver() -> AsyncDriver:
    global _driver
    if _driver is None:
        _driver = AsyncGraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_username, settings.neo4j_password),
        )
    return _driver


class Neo4jClient:
    """Async Neo4j client."""

    def __init__(self):
        self.driver = _get_driver()
        self.db = settings.neo4j_database

    async def verify_connection(self):
        await self.driver.verify_connectivity()

    async def run(self, cypher: str, params: dict | None = None) -> List[Dict[str, Any]]:
        async with self.driver.session(database=self.db) as session:
            result = await session.run(cypher, params or {})
            return await result.data()

    # ── Write operations ─────────────────────────────────────

    async def create_entity(
        self,
        name: str,
        entity_type: str,
        description: str = "",
        source: str = "",
        use_case: str = "",
    ) -> str:
        result = await self.run(
            """
            MERGE (e:Entity {name: $name, type: $type})
            ON CREATE SET e.description = $desc,
                          e.source      = $src,
                          e.use_case    = $uc,
                          e.created_at  = timestamp()
            ON MATCH SET  e.description = CASE WHEN $desc <> '' THEN $desc ELSE e.description END
            RETURN elementId(e) AS id
            """,
            {"name": name, "type": entity_type, "desc": description, "src": source, "uc": use_case},
        )
        return result[0]["id"] if result else ""

    async def create_relationship(
        self,
        from_name: str,
        to_name: str,
        relation_type: str,
    ) -> bool:
        result = await self.run(
            """
            MATCH (a:Entity {name: $from_name})
            MATCH (b:Entity {name: $to_name})
            MERGE (a)-[r:RELATES_TO {type: $rel_type}]->(b)
            ON CREATE SET r.weight = 1, r.created_at = timestamp()
            ON MATCH  SET r.weight = r.weight + 1
            RETURN r
            """,
            {"from_name": from_name, "to_name": to_name, "rel_type": relation_type},
        )
        return len(result) > 0

    # ── Read operations ──────────────────────────────────────

    async def search_entities(self, query_text: str, limit: int = 10) -> List[Dict]:
        return await self.run(
            """
            MATCH (e:Entity)
            WHERE toLower(e.name) CONTAINS toLower($search)
               OR toLower(e.description) CONTAINS toLower($search)
            OPTIONAL MATCH (e)-[]->(nb:Entity)
            WITH e, collect(nb.name)[..5] AS relations
            RETURN e.name        AS name,
                   e.type        AS type,
                   e.description AS description,
                   elementId(e)  AS id,
                   relations
            LIMIT $limit
            """,
            {"search": query_text, "limit": limit},
        )

    async def get_graph_data(
        self,
        use_case: str | None = None,
        limit: int = 100,
    ) -> Dict[str, List]:
        if use_case:
            nodes = await self.run(
                """
                MATCH (e:Entity) WHERE e.use_case = $uc
                RETURN elementId(e) AS id, e.name AS name,
                       e.type AS type, e.description AS description
                LIMIT $limit
                """,
                {"uc": use_case, "limit": limit},
            )
        else:
            nodes = await self.run(
                """
                MATCH (e:Entity)
                RETURN elementId(e) AS id, e.name AS name,
                       e.type AS type, e.description AS description
                LIMIT $limit
                """,
                {"limit": limit},
            )

        edges = await self.run(
            """
            MATCH (a:Entity)-[r]->(b:Entity)
            RETURN elementId(a) AS source, elementId(b) AS target,
                   r.type AS label, r.weight AS weight
            LIMIT $limit
            """,
            {"limit": limit * 2},
        )
        return {"nodes": nodes, "edges": edges}

    async def get_entity_neighbors(self, entity_name: str, hops: int = 2) -> List[Dict]:
        # hops is validated (1-3) at the API layer
        query = (
            f"MATCH path = (e:Entity {{name: $name}})-[*1..{hops}]-(nb:Entity) "
            "WITH DISTINCT nb "
            "RETURN nb.name AS name, nb.type AS type, nb.description AS description "
            "LIMIT 50"
        )
        return await self.run(query, {"name": entity_name})

    async def get_stats(self) -> Dict[str, int]:
        """Graph statistics — uses two separate queries to avoid Cypher scope issues."""
        entity_res = await self.run("MATCH (e:Entity) RETURN count(e) AS n")
        rel_res = await self.run("MATCH ()-[r]->() RETURN count(r) AS n")
        return {
            "entities": entity_res[0]["n"] if entity_res else 0,
            "relationships": rel_res[0]["n"] if rel_res else 0,
        }
