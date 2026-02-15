"""
api/routes/query.py — Query endpoints (standard + SSE streaming).
"""
from __future__ import annotations

import json
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from loguru import logger

from agents.orchestrator import run_pipeline
from llm.client import astream

router = APIRouter()


class QueryRequest(BaseModel):
    query:     str   = Field(..., min_length=1, max_length=2000)
    use_case:  Literal["general", "enterprise", "cloud", "incident", "policy", "research"] = "general"
    top_k:     int   = Field(5, ge=1, le=20)
    use_graph: bool  = True
    stream:    bool  = False


class QueryResponse(BaseModel):
    answer:          str
    reasoning:       str
    key_insights:    list[str]
    sources:         list[dict]
    confidence:      float
    retrieved_count: int
    use_case:        str


@router.post("", response_model=QueryResponse)
async def query(request: QueryRequest):
    """Run the multi-agent RAG pipeline and return a structured answer."""
    if request.stream:
        raise HTTPException(400, detail="Use POST /api/query/stream for streaming.")
    try:
        return await run_pipeline(
            query=request.query,
            use_case=request.use_case,
            top_k=request.top_k,
            use_graph=request.use_graph,
        )
    except Exception as exc:
        logger.error(f"Query error: {exc}")
        raise HTTPException(500, detail=str(exc))


@router.post("/stream")
async def stream_query(request: QueryRequest):
    """
    Stream the response using Server-Sent Events.
    Event types: status | reasoning | token | done | error
    """

    async def event_stream():
        def sse(data: dict) -> str:
            return f"data: {json.dumps(data)}\n\n"

        try:
            # Step 1 — Retrieval
            yield sse({"type": "status", "message": "Searching knowledge base..."})
            from rag.retriever import hybrid_retrieve
            docs = await hybrid_retrieve(
                query=request.query,
                k=request.top_k,
                use_case=request.use_case if request.use_case != "general" else None,
                use_graph=request.use_graph,
            )
            yield sse({"type": "status", "message": f"Found {len(docs)} documents. Analysing..."})

            # Step 2 — Reasoning
            from agents.reasoning_agent import reasoning_node
            state = {
                "query":         request.query,
                "use_case":      request.use_case,
                "top_k":         request.top_k,
                "use_graph":     request.use_graph,
                "stream":        True,
                "retrieved_docs": [
                    {
                        "content":         d.page_content,
                        "source":          d.metadata.get("source", ""),
                        "page":            d.metadata.get("page"),
                        "relevance_score": d.metadata.get("relevance_score", 0.0),
                        "source_type":     "document",
                    }
                    for d in docs
                ],
                "reasoning": "", "key_insights": [], "answer": "", "sources": [], "confidence": 0.0,
            }
            reasoned = await reasoning_node(state)
            yield sse({
                "type":       "reasoning",
                "insights":   reasoned["key_insights"],
                "confidence": reasoned["confidence"],
            })

            # Step 3 — Stream answer tokens
            yield sse({"type": "status", "message": "Generating answer..."})
            from agents.generator_agent import GENERATOR_SYSTEM_PROMPTS, GENERATOR_TEMPLATE
            system = GENERATOR_SYSTEM_PROMPTS.get(request.use_case, GENERATOR_SYSTEM_PROMPTS["general"])
            user_msg = GENERATOR_TEMPLATE.format(
                query=request.query,
                reasoning=reasoned["reasoning"],
                insights="\n".join(f"- {i}" for i in reasoned["key_insights"]),
                context_summary="\n".join(f"• {d['content'][:300]}" for d in state["retrieved_docs"][:5]),
                confidence=reasoned["confidence"],
            )
            async for token in astream(system, user_msg, temperature=0.7):
                yield sse({"type": "token", "content": token})

            sources = list({d["source"] for d in state["retrieved_docs"]})
            yield sse({"type": "done", "sources": sources, "confidence": reasoned["confidence"]})

        except Exception as exc:
            logger.error(f"Stream error: {exc}")
            yield sse({"type": "error", "message": str(exc)})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
