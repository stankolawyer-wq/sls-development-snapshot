from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


class AIProviderError(RuntimeError):
    def __init__(self, message: str, *, code: str = "provider_error") -> None:
        super().__init__(message)
        self.code = code


@dataclass
class AIProviderResult:
    content: str
    structured: dict[str, Any] = field(default_factory=dict)
    usage: dict[str, int] = field(default_factory=dict)
    model: str = ""
    provider_request_id: str = ""
    raw_metadata: dict[str, Any] = field(default_factory=dict)


class AIProvider(ABC):
    code = "base"
    title = "Base provider"
    external = False

    @abstractmethod
    def health(self) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def complete(
        self,
        *,
        instruction: dict[str, Any],
        messages: list[dict[str, Any]],
        context: dict[str, Any],
        response_schema: dict[str, Any] | None = None,
        options: dict[str, Any] | None = None,
    ) -> AIProviderResult:
        raise NotImplementedError
