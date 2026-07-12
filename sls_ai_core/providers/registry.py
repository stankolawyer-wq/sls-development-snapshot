from __future__ import annotations

from threading import RLock
from typing import Type

from .base import AIProvider, AIProviderError


class ProviderRegistry:
    def __init__(self) -> None:
        self._providers: dict[str, Type[AIProvider]] = {}
        self._lock = RLock()

    def register(self, provider_cls: Type[AIProvider]) -> Type[AIProvider]:
        code = str(provider_cls.code).strip()
        if not code:
            raise ValueError("Provider code is required.")
        with self._lock:
            self._providers[code] = provider_cls
        return provider_cls

    def create(self, code: str, **kwargs) -> AIProvider:
        try:
            provider_cls = self._providers[code]
        except KeyError as exc:
            raise AIProviderError(
                f"AI provider «{code}» не зареєстрований.",
                code="provider_not_registered",
            ) from exc
        return provider_cls(**kwargs)

    def codes(self) -> list[str]:
        return sorted(self._providers)

    def describe(self) -> list[dict]:
        result = []
        for code in self.codes():
            cls = self._providers[code]
            result.append({
                "code": code,
                "title": getattr(cls, "title", code),
                "external": bool(getattr(cls, "external", False)),
            })
        return result


provider_registry = ProviderRegistry()
