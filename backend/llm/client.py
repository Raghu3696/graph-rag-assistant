"""
llm/client.py — Unified LLM abstraction (OpenAI + Ollama).
"""
from __future__ import annotations

from typing import AsyncGenerator

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langchain_community.chat_models import ChatOllama
from loguru import logger

from config import get_settings

settings = get_settings()


def get_llm(temperature: float | None = None, streaming: bool = False):
    """Return configured LLM instance."""
    temp = temperature if temperature is not None else settings.agent_temperature

    if settings.llm_provider == "openai":
        return ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            temperature=temp,
            streaming=streaming,
        )
    elif settings.llm_provider == "ollama":
        return ChatOllama(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
            temperature=temp,
        )
    raise ValueError(f"Unknown LLM provider: {settings.llm_provider}")


async def agenerate(
    system_prompt: str,
    user_message: str,
    temperature: float | None = None,
) -> str:
    """Single async LLM call — returns full response string."""
    llm = get_llm(temperature=temperature)
    messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_message)]
    logger.debug(f"LLM call | provider={settings.llm_provider}")
    response = await llm.ainvoke(messages)
    return response.content


async def astream(
    system_prompt: str,
    user_message: str,
    temperature: float | None = None,
) -> AsyncGenerator[str, None]:
    """Streaming LLM call — yields text chunks."""
    llm = get_llm(temperature=temperature, streaming=True)
    messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_message)]
    async for chunk in llm.astream(messages):
        if chunk.content:
            yield chunk.content
