from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class ModelClient(ABC):
    """Abstract model interface. Implementations must be model-agnostic."""

    @abstractmethod
    def generate(
        self,
        prompt: str,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        **kwargs: Any,
    ) -> str:
        """Generate a text completion for the given prompt."""
        ...
