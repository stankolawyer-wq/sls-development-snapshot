from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.db import transaction

from sls_ai_core.context.builder import AIContextError, context_builder
from sls_ai_core.instructions.registry import instruction_registry
from sls_ai_core.models import AIRequest
from sls_ai_core.providers import AIProviderError, provider_registry
from sls_ai_core.providers import mock_provider  # noqa: F401

from .hashing import payload_hash
from .provider_config import resolve_provider


class AIGatewayError(RuntimeError):
    def __init__(self, message: str, *, code: str = "gateway_error", request=None) -> None:
        super().__init__(message)
        self.code = code
        self.request = request


@dataclass
class GatewayResponse:
    request: AIRequest
    content: str
    structured: dict[str, Any]
    usage: dict[str, Any]
    provider: str
    model: str


class AIGateway:
    @transaction.atomic
    def run(
        self,
        *,
        user,
        feature_code: str,
        instruction_code: str,
        messages: list[dict[str, Any]],
        context_scope: str = "none",
        context_object_ids: list[Any] | None = None,
        context_extra: dict[str, Any] | None = None,
        provider_code: str | None = None,
        external_transfer_confirmed: bool = False,
        contains_personal_data: bool = False,
        options: dict[str, Any] | None = None,
    ) -> GatewayResponse:
        instruction_registry.autodiscover_defaults()
        instruction = instruction_registry.get(instruction_code)
        if context_scope not in instruction.allowed_context_scopes:
            raise AIGatewayError(
                f"Instruction «{instruction_code}» не дозволяє context scope «{context_scope}».",
                code="context_scope_not_allowed",
            )

        resolved = resolve_provider(provider_code)
        provider = provider_registry.create(
            resolved.provider_type,
            model_name=resolved.model_name,
            settings=resolved.settings,
        )

        if provider.external and not instruction.external_transfer_allowed:
            raise AIGatewayError(
                "Ця AI-функція не дозволяє зовнішню передачу даних.",
                code="external_transfer_not_allowed",
            )
        if provider.external and not external_transfer_confirmed:
            raise AIGatewayError(
                "Потрібне явне підтвердження зовнішньої передачі даних.",
                code="external_transfer_not_confirmed",
            )

        try:
            context = context_builder.build(
                scope=context_scope,
                object_ids=context_object_ids,
                extra=context_extra,
            )
        except AIContextError as exc:
            raise AIGatewayError(str(exc), code="context_error") from exc

        input_payload = {
            "messages": messages,
            "context_scope": context_scope,
            "context_object_ids": context_object_ids or [],
            "options": options or {},
        }
        request = AIRequest.objects.create(
            user=user if getattr(user, "is_authenticated", False) else None,
            feature_code=feature_code,
            instruction_code=instruction.code,
            instruction_version=instruction.version,
            provider_code=resolved.code,
            model_name=resolved.model_name,
            context_scope=context_scope,
            context_objects=context.get("objects") or [],
            input_payload=input_payload,
            input_hash=payload_hash(input_payload),
            requires_approval=instruction.requires_approval,
            contains_personal_data=contains_personal_data,
            external_transfer_confirmed=external_transfer_confirmed,
        )
        request.mark_running()

        try:
            result = provider.complete(
                instruction=instruction.as_dict(),
                messages=messages,
                context=context,
                response_schema=instruction.response_schema or None,
                options=options or {},
            )
        except AIProviderError as exc:
            request.mark_failed(exc.code, str(exc))
            raise AIGatewayError(
                str(exc),
                code=exc.code,
                request=request,
            ) from exc
        except Exception as exc:
            request.mark_failed("unexpected_provider_error", str(exc))
            raise AIGatewayError(
                "Непередбачена помилка AI provider.",
                code="unexpected_provider_error",
                request=request,
            ) from exc

        output = {
            "content": result.content,
            "structured": result.structured,
            "provider_request_id": result.provider_request_id,
            "metadata": result.raw_metadata,
        }
        request.model_name = result.model or resolved.model_name
        request.save(update_fields=("model_name",))
        request.mark_succeeded(output, usage=result.usage)

        return GatewayResponse(
            request=request,
            content=result.content,
            structured=result.structured,
            usage=result.usage,
            provider=resolved.code,
            model=result.model or resolved.model_name,
        )

    def health(self, provider_code: str | None = None) -> dict[str, Any]:
        resolved = resolve_provider(provider_code)
        provider = provider_registry.create(
            resolved.provider_type,
            model_name=resolved.model_name,
            settings=resolved.settings,
        )
        return provider.health()


ai_gateway = AIGateway()
