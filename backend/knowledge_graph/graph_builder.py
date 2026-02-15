"""
knowledge_graph/graph_builder.py — Build the KG from documents.
"""
from __future__ import annotations

import asyncio
from typing import List

from langchain_core.documents import Document
from loguru import logger

from knowledge_graph.entity_extractor import extract_entities_and_relations
from knowledge_graph.neo4j_client import Neo4jClient


async def _process_chunk(
    text: str,
    source: str,
    use_case: str,
    client: Neo4jClient,
) -> tuple[int, int]:
    extracted = await extract_entities_and_relations(text, use_case=use_case)

    entities = extracted.get("entities", [])
    relationships = extracted.get("relationships", [])

    entity_names: set[str] = set()
    for ent in entities:
        name = ent.get("name", "").strip()
        if name:
            await client.create_entity(
                name=name,
                entity_type=ent.get("type", "OTHER"),
                description=ent.get("description", ""),
                source=source,
                use_case=use_case,
            )
            entity_names.add(name)

    rel_count = 0
    for rel in relationships:
        frm = rel.get("from", "").strip()
        to = rel.get("to", "").strip()
        if frm in entity_names and to in entity_names:
            if await client.create_relationship(frm, to, rel.get("type", "RELATED_TO")):
                rel_count += 1

    return len(entities), rel_count


async def build_knowledge_graph(
    documents: List[Document],
    source: str,
    use_case: str = "general",
    max_concurrent: int = 3,
) -> dict:
    """Extract entities from documents and store them in Neo4j."""
    client = Neo4jClient()
    semaphore = asyncio.Semaphore(max_concurrent)

    async def _bounded(doc: Document):
        async with semaphore:
            return await _process_chunk(doc.page_content, source, use_case, client)

    results = await asyncio.gather(*[_bounded(d) for d in documents], return_exceptions=True)

    total_entities = total_rels = 0
    for r in results:
        if isinstance(r, Exception):
            logger.warning(f"Chunk error: {r}")
        else:
            e, rel = r
            total_entities += e
            total_rels += rel

    logger.info(f"KG built | {source} | entities={total_entities} rels={total_rels}")
    return {"entities_created": total_entities, "relationships_created": total_rels}
