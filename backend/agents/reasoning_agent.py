"""
agents/reasoning_agent.py — Reasoning agent: chain-of-thought analysis.
"""
from __future__ import annotations

import json
import re

from loguru import logger

from llm.client import agenerate

_SYSTEM_PROMPTS = {
    "enterprise": (
        "You are an enterprise knowledge analyst. Identify the most relevant facts, "
        "policies, and technical details from the retrieved documents."
    ),
    "cloud": (
        "You are a cloud architecture expert. Identify architectural patterns, cost "
        "implications, and best practices from the retrieved context."
    ),
    "incident": (
        "You are an SRE and incident analyst. Identify root causes, timelines, and "
        "remediation steps from the retrieved logs and runbooks."
    ),
    "policy": (
        "You are a regulatory compliance expert. Identify requirements, contradictions, "
        "and compliance gaps from the retrieved regulations."
    ),
    "research": (
        "You are a research analyst. Compare methodologies, findings, and identify "
        "synthesis opportunities from the retrieved papers."
    ),
    "general": (
        "You are an expert analyst. Extract the key insights needed to answer the "
        "user's question from the retrieved documents."
    ),
}

_TEMPLATE = """Analyze the retrieved context and respond ONLY with JSON:

USER QUESTION: {query}

RETRIEVED CONTEXT:
{context}

JSON format:
{{
  "reasoning": "Step-by-step analysis...",
  "key_insights": ["insight 1", "insight 2", "insight 3"],
  "confidence": 0.85
}}"""


def _build_context(docs: list[dict]) -> str:
    parts = []
    for i, doc in enumerate(docs, 1):
        src = doc.get("source", "unknown")
        pg = doc.get("page", "")
        page_str = f" (page {pg})" if pg else ""
        parts.append(f"[{i}] {src}{page_str}\n{doc['content'][:800]}")
    return "\n\n---\n\n".join(parts)


def _parse(text: str) -> dict:
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass
    m = re.search(r"\{[\s\S]+\}", text)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            pass
    return {"reasoning": text[:2000], "key_insights": [], "confidence": 0.5}


async def reasoning_node(state: dict) -> dict:
    """Analyse retrieved docs with chain-of-thought reasoning."""
    query    = state["query"]
    use_case = state.get("use_case", "general")
    docs     = state.get("retrieved_docs", [])

    if not docs:
        logger.warning("[Reasoner] No documents to analyse")
        return {**state, "reasoning": "No relevant documents found.", "key_insights": [], "confidence": 0.0}

    system = _SYSTEM_PROMPTS.get(use_case, _SYSTEM_PROMPTS["general"])
    user_msg = _TEMPLATE.format(query=query, context=_build_context(docs))

    logger.info(f"[Reasoner] analysing {len(docs)} docs | use_case={use_case}")
    response = await agenerate(system_prompt=system, user_message=user_msg, temperature=0.1)
    parsed = _parse(response)

    logger.info(f"[Reasoner] confidence={parsed.get('confidence', 0):.2f} insights={len(parsed.get('key_insights', []))}")
    return {
        **state,
        "reasoning":    parsed.get("reasoning", ""),
        "key_insights": parsed.get("key_insights", []),
        "confidence":   float(parsed.get("confidence", 0.5)),
    }
