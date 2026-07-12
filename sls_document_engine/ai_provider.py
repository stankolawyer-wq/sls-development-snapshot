"""OpenAI Responses API provider for SLS Document Platform.

No API key is stored in code or database. Configure OPENAI_API_KEY in the
server environment. Requests use store=False.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


class AIProviderError(RuntimeError):
    pass


@dataclass(frozen=True)
class AIProviderStatus:
    enabled: bool
    provider: str
    model: str
    key_configured: bool
    endpoint: str


def provider_status() -> AIProviderStatus:
    return AIProviderStatus(
        enabled=os.getenv("SLS_AI_ENABLED", "1").strip().lower() not in {"0", "false", "no"},
        provider="openai",
        model=os.getenv("SLS_AI_MODEL", "gpt-5.6").strip() or "gpt-5.6",
        key_configured=bool(os.getenv("OPENAI_API_KEY", "").strip()),
        endpoint=os.getenv("OPENAI_RESPONSES_URL", "https://api.openai.com/v1/responses").strip(),
    )


def _output_text(payload: dict[str, Any]) -> str:
    for item in payload.get("output") or []:
        if item.get("type") != "message":
            continue
        for content in item.get("content") or []:
            if content.get("type") == "output_text":
                return str(content.get("text") or "")
    return str(payload.get("output_text") or "")


def structured_response(
    *,
    instructions: str,
    input_text: str,
    schema_name: str,
    schema: dict[str, Any],
    reasoning_effort: str = "medium",
    timeout: int = 180,
) -> tuple[dict[str, Any], dict[str, Any]]:
    status = provider_status()
    if not status.enabled:
        raise AIProviderError("AI вимкнено змінною SLS_AI_ENABLED.")
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise AIProviderError(
            "OPENAI_API_KEY не налаштовано. Додайте ключ у змінну середовища "
            "і перезапустіть Django."
        )

    body = {
        "model": status.model,
        "store": False,
        "reasoning": {"effort": reasoning_effort},
        "instructions": instructions,
        "input": input_text,
        "text": {
            "format": {
                "type": "json_schema",
                "name": schema_name,
                "strict": True,
                "schema": schema,
            }
        },
    }
    request = urllib.request.Request(
        status.endpoint,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            response_payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(detail)
            message = parsed.get("error", {}).get("message") or detail
        except json.JSONDecodeError:
            message = detail
        raise AIProviderError(f"OpenAI API HTTP {exc.code}: {message}") from exc
    except urllib.error.URLError as exc:
        raise AIProviderError(f"Не вдалося підключитися до OpenAI API: {exc.reason}") from exc
    except TimeoutError as exc:
        raise AIProviderError("OpenAI API не відповів у межах тайм-ауту.") from exc

    text = _output_text(response_payload)
    if not text:
        raise AIProviderError("OpenAI API повернув порожню структуровану відповідь.")
    try:
        result = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AIProviderError("OpenAI API повернув невалідний JSON.") from exc
    return result, {
        "response_id": response_payload.get("id"),
        "model": response_payload.get("model") or status.model,
        "usage": response_payload.get("usage") or {},
    }
