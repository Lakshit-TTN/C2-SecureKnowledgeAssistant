"""Thin LLM interface so the agent does not depend on one provider (and can be tested offline)."""

import time
from typing import Protocol, TypeVar

from pydantic import BaseModel

from app.config import get_settings

T = TypeVar("T", bound=BaseModel)


class StructuredLLM(Protocol):
    def generate(self, schema: type[T], system: str, user: str) -> T: ...


class GeminiLLM:
    """Gemini via langchain-google-genai, returning validated Pydantic objects."""

    def __init__(self, model: str | None = None, api_key: str | None = None, retries: int = 5):
        from langchain_google_genai import ChatGoogleGenerativeAI

        settings = get_settings()
        key = api_key or settings.google_api_key
        if not key:
            raise RuntimeError("GOOGLE_API_KEY is not set")
        # timeout stops a hung network call from blocking a request (or an eval run) forever.
        self._chat = ChatGoogleGenerativeAI(
            model=model or settings.llm_model, google_api_key=key, temperature=0,
            timeout=60, max_retries=1)
        self._retries = retries

    def generate(self, schema: type[T], system: str, user: str) -> T:
        runnable = self._chat.with_structured_output(schema)
        messages = [("system", system), ("human", user)]
        delay = 4.0
        for attempt in range(self._retries):
            try:
                result = runnable.invoke(messages)
                if result is None:
                    raise ValueError("empty model response")
                return result
            except Exception:  # rate limit or transient failure: back off and retry
                if attempt == self._retries - 1:
                    raise
                time.sleep(delay)
                delay *= 2
        raise RuntimeError("unreachable")
