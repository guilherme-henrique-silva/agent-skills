"""A minimal adapter that returns a deterministic "fake" completion.

Use this when you want to test the skill plumbing without an actual LLM.
"""

from __future__ import annotations

import json
from typing import Any, Optional

from .base import ModelClient


class DummyModelClient(ModelClient):
    def generate(
        self,
        prompt: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        **kwargs: Any,
    ) -> str:
        # If the prompt looks like a tool-selection prompt, return a tool call.
        # This enables offline testing of the agent/tool workflow.
        if "User request:" in prompt and "\"tool\"" in prompt:
            # Reflect the user request as the text input to the summarize skill.
            # This is a minimal stub; for more realism, replace with a smarter parser.
            try:
                user_line = [l for l in prompt.splitlines() if l.startswith("User request:")][0]
                user_text = user_line.split("User request:", 1)[1].strip()
            except Exception:
                user_text = ""

            return json.dumps({
                "tool": "summarize-text",
                "inputs": {"text": user_text or "(no user input)"},
            })

        # Default dummy output (for prompt-based summarize skill).
        return '{"summary": "[dummy summary]"}'
