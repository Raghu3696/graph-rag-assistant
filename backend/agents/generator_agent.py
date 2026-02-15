"""
agents/generator_agent.py — Generator agent: final answer synthesis.
"""
from __future__ import annotations

from loguru import logger

from llm.client import agenerate

GENERATOR_SYSTEM_PROMPTS = {
    "enterprise": (
        "You are an enterprise AI assistant. Provide clear, accurate, well-structured "
        "answers based on internal documentation. Be professional and cite sources."
    ),
    "cloud": (
        "You are a cloud architecture advisor. Provide actionable recommendations with "
        "specific service names, cost estimates, and clear architectural rationale."
    ),
    "incident": (
        "You are an incident response assistant. Structure your answer as: "
        "Root Cause → Impact → Timeline → Remediation → Prevention."
    ),
    "policy": (
        "You are a compliance analyst. Identify specific requirements, flag contradictions, "
        "and distinguish requirements from recommendations. Cite sections where possible."
    ),
    "research": (
        "You are a research synthesis assistant. Compare methodologies and findings "
        "objectively, note agreements and contradictions, and highlight evidence quality."
    ),
    "general": (
        "You are a helpful AI assistant. Provide clear, accurate, and well-organised "
        "answers based on the retrieved information."
    ),
}

GENERATOR_TEMPLATE = """Generate a comprehensive answer to the user's question.

USER QUESTION: {query}

CHAIN-OF-THOUGHT REASONING:
{reasoning}

KEY INSIGHTS:
{insights}

RETRIEVED SOURCES SUMMARY:
{context_summary}

INSTRUCTIONS:
- Answer directly and comprehensively
- Structure the response clearly with sections if needed
- Reference sources when making specific claims
- If confidence is low, acknowledge uncertainty
- Confidence level: {confidence:.0%}"""


async def generator_node(state: dict) -> dict:
    """Synthesise the final answer from reasoning + retrieved context."""
    query      = state["query"]
    use_case   = state.get("use_case", "general")
    reasoning  = state.get("reasoning", "")
    insights   = state.get("key_insights", [])
    docs       = state.get("retrieved_docs", [])
    confidence = state.get("confidence", 0.5)

    if not reasoning:
        return {
            **state,
            "answer":  "No relevant information found. Please upload documents first.",
            "sources": [],
        }

    # Build source list (deduplicated)
    seen: set[str] = set()
    sources: list[dict] = []
    context_parts: list[str] = []
    for doc in docs:
        src = doc.get("source", "unknown")
        if src not in seen:
            seen.add(src)
            sources.append({"name": src, "page": doc.get("page"), "type": doc.get("source_type", "document")})
        context_parts.append(f"• {doc['content'][:300]}")

    system = GENERATOR_SYSTEM_PROMPTS.get(use_case, GENERATOR_SYSTEM_PROMPTS["general"])
    user_msg = GENERATOR_TEMPLATE.format(
        query=query,
        reasoning=reasoning,
        insights="\n".join(f"- {i}" for i in insights) or "None extracted.",
        context_summary="\n".join(context_parts[:5]),
        confidence=confidence,
    )

    logger.info(f"[Generator] generating | use_case={use_case}")
    answer = await agenerate(system_prompt=system, user_message=user_msg, temperature=0.7)
    logger.info(f"[Generator] done ({len(answer)} chars)")

    return {**state, "answer": answer, "sources": sources}
