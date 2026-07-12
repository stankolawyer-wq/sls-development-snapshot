from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

from .base import AIProvider, AIProviderError, AIProviderResult
from .registry import provider_registry


DEFAULT_RESPONSES_URL = "https://api.openai.com/v1/responses"
DEFAULT_MODELS_URL = "https://api.openai.com/v1/models"


def _api_key() -> str:
    return os.getenv("OPENAI_API_KEY", "").strip()


def _read_json_response(response) -> dict[str, Any]:
    raw = response.read().decode("utf-8")
    return json.loads(raw)


def _extract_output_text(payload: dict[str, Any]) -> str:
    direct = payload.get("output_text")
    if isinstance(direct, str) and direct:
        return direct

    parts: list[str] = []
    for item in payload.get("output") or []:
        if item.get("type") != "message":
            continue
        for content in item.get("content") or []:
            if content.get("type") in {"output_text", "text"}:
                text = content.get("text")
                if isinstance(text, str):
                    parts.append(text)
    return "\n".join(parts).strip()


def _error_message(exc: urllib.error.HTTPError) -> str:
    try:
        payload = json.loads(
            exc.read().decode("utf-8", errors="replace")
        )
        error = payload.get("error") or {}
        message = error.get("message")
        code = error.get("code") or error.get("type")
        if message:
            return f"{message}" + (f" [{code}]" if code else "")
    except Exception:
        pass
    return f"OpenAI API HTTP {exc.code}: {exc.reason}"


@provider_registry.register
class OpenAIResponsesProvider(AIProvider):
    code = "openai"
    title = "OpenAI Responses API"
    external = True

    def __init__(
        self,
        *,
        model_name: str = "",
        settings: dict | None = None,
    ) -> None:
        self.settings = settings or {}
        self.model_name = (
            model_name
            or os.getenv("SLS_OPENAI_MODEL", "").strip()
        )
        self.responses_url = str(
            self.settings.get("responses_url")
            or os.getenv("OPENAI_RESPONSES_URL")
            or DEFAULT_RESPONSES_URL
        )
        self.models_url = str(
            self.settings.get("models_url")
            or os.getenv("OPENAI_MODELS_URL")
            or DEFAULT_MODELS_URL
        )
        self.timeout = int(self.settings.get("timeout_seconds") or 180)

    def health(self) -> dict[str, Any]:
        key_ok = bool(_api_key())
        model_ok = bool(self.model_name)
        return {
            "ok": key_ok and model_ok,
            "provider": self.code,
            "model": self.model_name or "не налаштовано",
            "external": True,
            "key_configured": key_ok,
            "model_configured": model_ok,
            "message": (
                "OpenAI Provider налаштовано."
                if key_ok and model_ok
                else (
                    "Потрібно налаштувати OPENAI_API_KEY і модель."
                )
            ),
        }

    def list_models(self) -> list[str]:
        key = _api_key()
        if not key:
            raise AIProviderError(
                "OPENAI_API_KEY не налаштовано.",
                code="openai_key_missing",
            )
        request = urllib.request.Request(
            self.models_url,
            headers={"Authorization": f"Bearer {key}"},
            method="GET",
        )
        try:
            with urllib.request.urlopen(
                request,
                timeout=min(self.timeout, 60),
            ) as response:
                payload = _read_json_response(response)
        except urllib.error.HTTPError as exc:
            raise AIProviderError(
                _error_message(exc),
                code="openai_models_http_error",
            ) from exc
        except urllib.error.URLError as exc:
            raise AIProviderError(
                f"Не вдалося з’єднатися з OpenAI: {exc.reason}",
                code="openai_connection_error",
            ) from exc

        return sorted(
            str(item.get("id"))
            for item in payload.get("data") or []
            if item.get("id")
        )

    def complete(
        self,
        *,
        instruction: dict[str, Any],
        messages: list[dict[str, Any]],
        context: dict[str, Any],
        response_schema: dict[str, Any] | None = None,
        options: dict[str, Any] | None = None,
    ) -> AIProviderResult:
        key = _api_key()
        if not key:
            raise AIProviderError(
                "OPENAI_API_KEY не налаштовано у Windows environment.",
                code="openai_key_missing",
            )
        if not self.model_name:
            raise AIProviderError(
                "Для OpenAI Provider не вибрано модель.",
                code="openai_model_missing",
            )

        options = options or {}
        input_items: list[dict[str, Any]] = []

        context_objects = context.get("objects") or []
        context_facts = context.get("facts") or {}
        if context_objects or context_facts:
            input_items.append({
                "role": "user",
                "content": (
                    "SLS_CONTEXT_JSON:\n"
                    + json.dumps(
                        {
                            "scope": context.get("scope"),
                            "objects": context_objects,
                            "facts": context_facts,
                            "missing": context.get("missing") or [],
                        },
                        ensure_ascii=False,
                        default=str,
                    )
                ),
            })

        for item in messages:
            role = str(item.get("role") or "user")
            if role not in {"user", "assistant", "system"}:
                role = "user"
            input_items.append({
                "role": role,
                "content": str(item.get("content") or ""),
            })

        body: dict[str, Any] = {
            "model": self.model_name,
            "store": False,
            "instructions": str(
                instruction.get("system_instruction") or ""
            ),
            "input": input_items,
        }

        if response_schema:
            body["text"] = {
                "format": {
                    "type": "json_schema",
                    "name": str(
                        instruction.get("code")
                        or "sls_structured_output"
                    ).replace(".", "_")[:64],
                    "schema": response_schema,
                    "strict": True,
                }
            }

        if options.get("temperature") is not None:
            body["temperature"] = options["temperature"]
        if options.get("max_output_tokens"):
            body["max_output_tokens"] = int(
                options["max_output_tokens"]
            )

        request = urllib.request.Request(
            self.responses_url,
            data=json.dumps(
                body,
                ensure_ascii=False,
            ).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=self.timeout,
            ) as response:
                payload = _read_json_response(response)
        except urllib.error.HTTPError as exc:
            raise AIProviderError(
                _error_message(exc),
                code="openai_http_error",
            ) from exc
        except urllib.error.URLError as exc:
            raise AIProviderError(
                f"Не вдалося з’єднатися з OpenAI: {exc.reason}",
                code="openai_connection_error",
            ) from exc
        except TimeoutError as exc:
            raise AIProviderError(
                "OpenAI API не відповів у встановлений час.",
                code="openai_timeout",
            ) from exc

        output_text = _extract_output_text(payload)
        structured: dict[str, Any] = {}
        if response_schema and output_text:
            try:
                structured = json.loads(output_text)
            except json.JSONDecodeError as exc:
                raise AIProviderError(
                    "OpenAI повернув відповідь, яка не є валідним JSON.",
                    code="openai_invalid_structured_output",
                ) from exc

        usage_raw = payload.get("usage") or {}
        input_units = int(usage_raw.get("input_tokens") or 0)
        output_units = int(usage_raw.get("output_tokens") or 0)
        total_units = int(
            usage_raw.get("total_tokens")
            or input_units + output_units
        )

        return AIProviderResult(
            content=output_text,
            structured=structured,
            usage={
                "input_units": input_units,
                "output_units": output_units,
                "total_units": total_units,
            },
            model=str(payload.get("model") or self.model_name),
            provider_request_id=str(payload.get("id") or ""),
            raw_metadata={
                "status": payload.get("status"),
                "store": False,
                "incomplete_details": payload.get(
                    "incomplete_details"
                ),
            },
        )
