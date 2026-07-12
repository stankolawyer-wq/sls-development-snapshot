from __future__ import annotations

import json
import uuid
from typing import Any

from .base import AIProvider, AIProviderResult
from .registry import provider_registry


@provider_registry.register
class MockAIProvider(AIProvider):
    code = "mock"
    title = "SLS Mock Provider"
    external = False

    def __init__(self, *, model_name: str = "mock-enterprise-1.0", settings: dict | None = None) -> None:
        self.model_name = model_name
        self.settings = settings or {}

    def health(self) -> dict[str, Any]:
        return {
            "ok": True,
            "provider": self.code,
            "model": self.model_name,
            "external": False,
            "message": "Mock Provider готовий. Дані не передаються назовні.",
        }

    def complete(
        self,
        *,
        instruction: dict[str, Any],
        messages: list[dict[str, Any]],
        context: dict[str, Any],
        response_schema: dict[str, Any] | None = None,
        options: dict[str, Any] | None = None,
    ) -> AIProviderResult:
        last_user = next(
            (item.get("content", "") for item in reversed(messages) if item.get("role") == "user"),
            "",
        )
        scope = context.get("scope", "none")
        object_count = len(context.get("objects") or [])
        feature = instruction.get("code", "foundation.echo")
        structured = {
            "status": "mock",
            "feature": feature,
            "context_scope": scope,
            "context_object_count": object_count,
            "received_text": last_user,
            "next_stage": "Підключення реального provider виконується окремим релізом.",
        }
        content = (
            "SLS AI Core працює через Mock Provider.\n\n"
            f"Функція: {feature}\n"
            f"Контекст: {scope} ({object_count} об’єктів)\n"
            f"Запит: {last_user or '—'}\n\n"
            "Жодні дані не були передані зовнішньому сервісу."
        )
        input_units = sum(len(str(item.get("content", ""))) for item in messages)
        output_units = len(content)
        return AIProviderResult(
            content=content,
            structured=structured,
            usage={
                "input_units": input_units,
                "output_units": output_units,
                "total_units": input_units + output_units,
            },
            model=self.model_name,
            provider_request_id=f"mock-{uuid.uuid4()}",
            raw_metadata={"schema_requested": bool(response_schema)},
        )
