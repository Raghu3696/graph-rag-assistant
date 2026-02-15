"""
agents/orchestrator.py — LangGraph multi-agent pipeline.

  [Retriever Agent] → [Reasoning Agent] → [Generator Agent]
"""
from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import StateGraph, END
from loguru import logger

from agents.retriever_agent import retriever_node
from agents.reasoning_agent import reasoning_node
from agents.generator_agent import generator_node


class AgentState(TypedDict):
    # Input
    query: str
    use_case: str
    top_k: int
    use_graph: bool
    stream: bool
    # Retriever output
    retrieved_docs: list[dict]
    # Reasoner output
    reasoning: str
    key_insights: list[str]
    # Generator output
    answer: str
    sources: list[dict]
    confidence: float


def _build_graph() -> Any:
    wf = StateGraph(AgentState)
    wf.add_node("retriever", retriever_node)
    wf.add_node("reasoner",  reasoning_node)
    wf.add_node("generator", generator_node)
    wf.set_entry_point("retriever")
    wf.add_edge("retriever", "reasoner")
    wf.add_edge("reasoner",  "generator")
    wf.add_edge("generator", END)
    return wf.compile()


_graph = None


def get_graph() -> Any:
    global _graph
    if _graph is None:
        _graph = _build_graph()
    return _graph


async def run_pipeline(
    query: str,
    use_case: str = "general",
    top_k: int = 5,
    use_graph: bool = True,
    stream: bool = False,
) -> dict:
    """Run the full 3-agent pipeline and return a structured result."""
    initial: AgentState = {
        "query": query,
        "use_case": use_case,
        "top_k": top_k,
        "use_graph": use_graph,
        "stream": stream,
        "retrieved_docs": [],
        "reasoning": "",
        "key_insights": [],
        "answer": "",
        "sources": [],
        "confidence": 0.0,
    }

    logger.info(f"Pipeline start | use_case={use_case} | query='{query[:80]}'")
    final = await get_graph().ainvoke(initial)
    logger.info(f"Pipeline done  | confidence={final['confidence']:.2f} | docs={len(final['retrieved_docs'])}")

    return {
        "answer":          final["answer"],
        "reasoning":       final["reasoning"],
        "key_insights":    final["key_insights"],
        "sources":         final["sources"],
        "confidence":      final["confidence"],
        "retrieved_count": len(final["retrieved_docs"]),
        "use_case":        use_case,
    }
