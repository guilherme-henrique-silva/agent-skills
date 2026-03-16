"""OpenAI adapter using the `openai` package.

This is intentionally minimal; it acts as a thin adapter and keeps the skill
logic separate from the model invocation.
"""

from __future__ import annotations

import os
from typing import Any, Dict, Optional

import openai

from .base import ModelClient


class OpenAIModelClient(ModelClient):
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4.1"):
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY is not set")

        openai.api_key = self.api_key
        self.model = model

    def generate(
        self,
        prompt: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        **kwargs: Any,
    ) -> str:
        request: Dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
        }
        if max_tokens is not None:
            request["max_tokens"] = max_tokens
        if temperature is not None:
            request["temperature"] = temperature
        request.update(kwargs)

        response = openai.Completion.create(**request)
        # The OpenAI completion API returns a list of choices.
        return response.choices[0].text.strip()
