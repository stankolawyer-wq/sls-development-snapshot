from __future__ import annotations

import os

from django.apps import apps
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.urls import NoReverseMatch, reverse

from sls_ai_core.instructions.registry import instruction_registry
from sls_ai_core.models import AIProviderProfile
from sls_ai_core.providers import provider_registry
from sls_ai_core.providers.openai_provider import OpenAIResponsesProvider


class Command(BaseCommand):
    help = "Full acceptance gate for the complete SLS AI Platform."

    def add_arguments(self, parser):
        parser.add_argument("--strict", action="store_true")
        parser.add_argument("--live-openai", action="store_true")

    def handle(self, *args, **options):
        instruction_registry.autodiscover_defaults()
        tables = set(connection.introspection.table_names())

        try:
            workspace_url = reverse("sls_ai_core:workspace")
            context_url = reverse("sls_ai_core:api_context_search")
            routing_ok = (
                workspace_url == "/ai/"
                and context_url == "/ai/api/context-search/"
            )
        except NoReverseMatch:
            routing_ok = False

        profile = AIProviderProfile.objects.filter(
            code="openai",
            enabled=True,
            provider_type="openai",
        ).first()

        checks = {
            "ai_core_app": apps.is_installed("sls_ai_core"),
            "openai_provider_registered": (
                "openai" in provider_registry.codes()
            ),
            "workspace_instruction": any(
                item.code == "workspace.assistant"
                for item in instruction_registry.all()
            ),
            "final_workspace_routing": routing_ok,
            "provider_profile": profile is not None,
            "openai_key_environment": bool(
                os.getenv("OPENAI_API_KEY", "").strip()
            ),
            "ai_request_table": "sls_ai_core_airequest" in tables,
            "document_analysis_table": (
                "sls_ai_core_aidocumentanalysis" in tables
            ),
            "legal_analysis_table": (
                "sls_ai_core_ailegalanalysis" in tables
            ),
            "knowledge_table": (
                "sls_ai_core_aiknowledgechunk" in tables
            ),
        }

        self.stdout.write("SLS AI Platform — Full Acceptance")
        failures = []
        for name, passed in checks.items():
            marker = (
                self.style.SUCCESS("[OK]")
                if passed else self.style.ERROR("[FAIL]")
            )
            self.stdout.write(f"{marker} {name}")
            if not passed:
                failures.append(name)

        if options["live_openai"] and profile:
            try:
                provider = OpenAIResponsesProvider(
                    model_name=profile.model_name,
                    settings=profile.settings_json,
                )
                models = provider.list_models()
                live_ok = profile.model_name in models
            except Exception as exc:
                live_ok = False
                self.stdout.write(
                    self.style.ERROR(
                        f"[FAIL] live_openai: {exc}"
                    )
                )
            else:
                marker = (
                    self.style.SUCCESS("[OK]")
                    if live_ok else self.style.ERROR("[FAIL]")
                )
                self.stdout.write(
                    f"{marker} live_openai_model: {profile.model_name}"
                )
            if not live_ok:
                failures.append("live_openai")

        if failures and options["strict"]:
            raise CommandError("; ".join(failures))

        if failures:
            self.stdout.write(
                self.style.ERROR(
                    f"Platform acceptance failed: {len(failures)}"
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    "SLS AI Platform is ready for final live acceptance."
                )
            )
