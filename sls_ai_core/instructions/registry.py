from __future__ import annotations

from dataclasses import asdict, dataclass, field
from threading import RLock
from typing import Any


@dataclass(frozen=True)
class AIInstruction:
    code: str
    title: str
    version: str
    system_instruction: str
    allowed_context_scopes: tuple[str, ...] = ("none",)
    response_schema: dict[str, Any] = field(default_factory=dict)
    requires_approval: bool = False
    external_transfer_allowed: bool = False
    tags: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["allowed_context_scopes"] = list(self.allowed_context_scopes)
        payload["tags"] = list(self.tags)
        return payload


class InstructionRegistry:
    def __init__(self) -> None:
        self._items: dict[str, AIInstruction] = {}
        self._lock = RLock()
        self._defaults_loaded = False

    def register(self, instruction: AIInstruction) -> AIInstruction:
        with self._lock:
            self._items[instruction.code] = instruction
        return instruction

    def get(self, code: str) -> AIInstruction:
        try:
            return self._items[code]
        except KeyError as exc:
            raise KeyError(f"AI instruction not registered: {code}") from exc

    def all(self) -> list[AIInstruction]:
        return [self._items[key] for key in sorted(self._items)]

    def autodiscover_defaults(self) -> None:
        if self._defaults_loaded:
            return
        from . import defaults  # noqa: F401
        self._defaults_loaded = True


instruction_registry = InstructionRegistry()
