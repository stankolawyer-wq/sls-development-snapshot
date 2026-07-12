from __future__ import annotations

import os

from django.core.management.base import BaseCommand, CommandError

from sls_ai_core.models import AIProviderProfile
from sls_ai_core.providers.openai_provider import OpenAIResponsesProvider


class Command(BaseCommand):
    help = "Configure the non-secret OpenAI Provider Profile."

    def add_arguments(self, parser):
        parser.add_argument("--model", required=True)
        parser.add_argument("--title", default="OpenAI")
        parser.add_argument("--default", action="store_true")
        parser.add_argument("--live-check", action="store_true")

    def handle(self, *args, **options):
        model = str(options["model"]).strip()
        if not model:
            raise CommandError("Model name is required.")

        if options["default"]:
            AIProviderProfile.objects.update(is_default=False)

        profile, created = AIProviderProfile.objects.update_or_create(
            code="openai",
            defaults={
                "title": options["title"],
                "provider_type": "openai",
                "model_name": model,
                "enabled": True,
                "is_default": bool(options["default"]),
                "settings_json": {
                    "timeout_seconds": 180,
                },
                "notes": (
                    "Secret is read only from OPENAI_API_KEY."
                ),
            },
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"[OK] OpenAI profile {'created' if created else 'updated'}: "
                f"{profile.model_name}"
            )
        )

        if options["live_check"]:
            provider = OpenAIResponsesProvider(
                model_name=profile.model_name,
                settings=profile.settings_json,
            )
            models = provider.list_models()
            if model not in models:
                raise CommandError(
                    f"Model «{model}» is not available to this API account."
                )
            self.stdout.write(
                self.style.SUCCESS(
                    f"[OK] API key works; model «{model}» is available."
                )
            )
