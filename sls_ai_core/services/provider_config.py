from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.conf import settings

from sls_ai_core.models import AIProviderProfile


@dataclass
class ResolvedProvider:
    code: str
    provider_type: str
    model_name: str
    settings: dict[str, Any]
    enabled: bool


def resolve_provider(code: str | None = None) -> ResolvedProvider:
    default_code = getattr(settings, "SLS_AI_DEFAULT_PROVIDER", "mock")
    target = code or default_code

    profile = AIProviderProfile.objects.filter(code=target, enabled=True).first()
    if profile:
        return ResolvedProvider(
            code=profile.code,
            provider_type=profile.provider_type,
            model_name=profile.model_name or "mock-enterprise-1.0",
            settings=profile.settings_json or {},
            enabled=profile.enabled,
        )

    # Foundation must work before an administrator creates DB profiles.
    return ResolvedProvider(
        code="mock",
        provider_type="mock",
        model_name="mock-enterprise-1.0",
        settings={},
        enabled=True,
    )
