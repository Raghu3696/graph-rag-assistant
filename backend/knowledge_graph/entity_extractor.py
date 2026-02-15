"""
knowledge_graph/entity_extractor.py — LLM-powered entity & relation extraction.
"""
from __future__ import annotations

import json
import re

from loguru import logger

from llm.client import agenerate

_SYSTEM_PROMPT = """You are an expert knowledge graph builder.
Extract named entities and relationships from the given text.
Respond ONLY with valid JSON — no explanation, no markdown fences:
{
  "entities": [
    {"name": "...", "type": "PERSON|ORG|TECH|CONCEPT|REGULATION|SERVICE|METRIC|OTHER", "description": "..."}
  ],
  "relationships": [
    {"from": "entity_name", "to": "entity_name", "type": "USES|REQUIRES|PART_OF|RELATED_TO|CONTRADICTS|SUPPORTS|COSTS|IMPLEMENTS"}
  ]
}
Rules:
- Extract 3–15 entities per chunk
- Only include relationships between extracted entities
- Keep descriptions under 100 characters
- Normalize entity names to Title Case"""


def _parse_json(text: str) -> dict:
    """Robustly extract JSON from LLM response."""
    # Direct parse
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass
    # Markdown code fence
    m = re.search(r"```(?:json)?\s*([\s\S]+?)```", text)
    if m:
        try:
            return json.loads(m.group(1).strip())
        except json.JSONDecodeError:
            pass
    # First JSON object in response
    m = re.search(r"\{[\s\S]+\}", text)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            pass
    logger.warning("Could not parse entity extraction JSON")
    return {"entities": [], "relationships": []}


async def extract_entities_and_relations(text: str, use_case: str = "general") -> dict:
    """
    Extract entities and relationships from a text chunk via LLM.
    Returns {"entities": [...], "relationships": [...]}.
    """
    truncated = text[:3000]
    try:
        response = await agenerate(
            system_prompt=_SYSTEM_PROMPT,
            user_message=f"Use case: {use_case}\n\nText:\n{truncated}",
            temperature=0.0,
        )
        result = _parse_json(response)
        logger.debug(
            f"Extracted {len(result.get('entities', []))} entities, "
            f"{len(result.get('relationships', []))} relationships"
        )
        return result
    except Exception as exc:
        logger.error(f"Entity extraction failed: {exc}")
        return {"entities": [], "relationships": []}
