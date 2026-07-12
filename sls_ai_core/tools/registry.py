from __future__ import annotations

from dataclasses import asdict, dataclass
from threading import RLock
from typing import Any, Callable


@dataclass(frozen=True)
class AITool:
    code: str
    title: str
    description: str
    execute: Callable[[dict[str, Any]], dict[str, Any]]
    requires_approval: bool = True
    read_only: bool = False

    def metadata(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "title": self.title,
            "description": self.description,
            "requires_approval": self.requires_approval,
            "read_only": self.read_only,
        }


class ToolRegistry:
    def __init__(self) -> None:
        self._items: dict[str, AITool] = {}
        self._lock = RLock()
        self._defaults_loaded = False

    def register(self, tool: AITool) -> AITool:
        with self._lock:
            self._items[tool.code] = tool
        return tool

    def get(self, code: str) -> AITool:
        try:
            return self._items[code]
        except KeyError as exc:
            raise KeyError(f"AI tool not registered: {code}") from exc

    def all(self) -> list[AITool]:
        return [self._items[key] for key in sorted(self._items)]

    def autodiscover_defaults(self) -> None:
        if self._defaults_loaded:
            return
        from . import defaults  # noqa: F401
        self._defaults_loaded = True


tool_registry = ToolRegistry()
