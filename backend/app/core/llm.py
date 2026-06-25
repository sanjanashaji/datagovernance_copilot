"""LLM providers: Gemini (primary) and Groq (fallback)."""

from functools import lru_cache
from typing import Literal

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq

from app.core.config import get_settings


Provider = Literal["gemini", "groq"]


@lru_cache
def get_llm(provider: Provider | None = None) -> BaseChatModel:
    settings = get_settings()
    selected = provider or settings.llm_provider

    if selected == "groq":
        if not settings.groq_api_key:
            raise ValueError("GROQ_API_KEY is required when using Groq provider")
        return ChatGroq(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            temperature=0.1,
        )

    if not settings.gemini_api_key:
        raise ValueError("GEMINI_API_KEY is required when using Gemini provider")
    return ChatGoogleGenerativeAI(
        google_api_key=settings.gemini_api_key,
        model=settings.gemini_model,
        temperature=0.1,
    )


def get_fallback_llm() -> BaseChatModel | None:
    settings = get_settings()
    try:
        if settings.llm_provider == "gemini" and settings.groq_api_key:
            return get_llm("groq")
        if settings.llm_provider == "groq" and settings.gemini_api_key:
            return get_llm("gemini")
    except ValueError:
        return None
    return None
